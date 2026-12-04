"""Burned-in text check on DICOM pixel data for de-identification (R10-01). De-id only, BR-042.

Fail closed: anything short of the engine running on real pixel data and returning well-formed
boxes is "not_checked", which strict de-id rejects. Detected text is never logged or returned.
numpy/PIL/the OCR engine are imported lazily so base installs (no `ocr` extra) still import this.
"""

from __future__ import annotations

import io
import logging
import math
from concurrent.futures import ThreadPoolExecutor

from pydicom.dataset import Dataset

from medilens_worker.imaging.deid import OcrResult
from medilens_worker.ocr.engine import OcrEngine
from medilens_worker.ocr.types import OcrBox

# A box at or above this score is text. Boxes without a score (PaddleVietOcrEngine) count as text.
MIN_TEXT_CONFIDENCE = 0.5
OCR_TIMEOUT_S = 30.0

log = logging.getLogger("medilens_worker")


def render_8bit(ds: Dataset):
    """Stored pixels -> rescaled values -> full-range window -> uint8, MONOCHROME1 inverted."""
    import numpy as np  # noqa: PLC0415

    arr = ds.pixel_array
    if arr.ndim != 2:  # multi-frame or colour: not a CT slice we can vouch for
        raise ValueError("unsupported_pixel_shape")
    hu = arr * float(ds.get("RescaleSlope", 1) or 1) + float(ds.get("RescaleIntercept", 0) or 0)
    lo, hi = float(hu.min()), float(hu.max())
    # widest window: burned-in text sits at extreme values, outside any clinical preset
    out = np.zeros(hu.shape) if hi == lo else (hu - lo) / (hi - lo) * 255
    if ds.get("PhotometricInterpretation") == "MONOCHROME1":
        out = 255 - out
    return np.rint(out).astype(np.uint8)


class PixelBurnedInOcr:
    """BurnedInOcr over every slice's pixels; `engine` defaults to the PaddleOCR adapter."""

    def __init__(self, engine: OcrEngine | None = None, *, timeout_s: float = OCR_TIMEOUT_S):
        self._engine, self._timeout_s = engine, timeout_s
        # one worker: engine calls never overlap; after a hang later calls time out too (closed)
        self._pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="burned-in-ocr")

    def check(self, ds: Dataset) -> OcrResult:
        try:
            png = self._png(ds)
        except Exception:  # noqa: BLE001 - missing/compressed/truncated PixelData, no numpy/PIL
            return _not_checked("pixels_unreadable")
        try:
            boxes = self._pool.submit(self._recognize, png).result(timeout=self._timeout_s)
        except Exception:  # noqa: BLE001 - import error, engine error or timeout; never echo text
            return _not_checked("engine_failed")
        if not isinstance(boxes, list) or not all(_valid(b) for b in boxes):
            return _not_checked("engine_output_invalid")
        hit = any(b.confidence is None or b.confidence >= MIN_TEXT_CONFIDENCE for b in boxes)
        return "text_found" if hit else "clean"

    def _recognize(self, png: bytes) -> object:
        if self._engine is None:
            from medilens_worker.ocr.adapters import PaddleVietOcrEngine  # noqa: PLC0415

            self._engine = PaddleVietOcrEngine()
        return self._engine.recognize(png)

    @staticmethod
    def _png(ds: Dataset) -> bytes:
        from PIL import Image  # noqa: PLC0415

        buf = io.BytesIO()
        Image.fromarray(render_8bit(ds), mode="L").save(buf, format="PNG")
        return buf.getvalue()


def _valid(b: object) -> bool:
    c = getattr(b, "confidence", None)
    return isinstance(b, OcrBox) and (
        c is None or (isinstance(c, float | int) and math.isfinite(c))
    )


def _not_checked(reason: str) -> OcrResult:
    log.warning("burned_in_ocr_not_checked reason=%s", reason)  # reason code only, no PHI
    return "not_checked"
