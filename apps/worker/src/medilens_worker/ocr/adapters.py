"""Production engine: PaddleOCR text detection + VietOCR recognition.

Chosen by ml/eval/ocr_bakeoff/REPORT.md (lowest CER, 4.40% vs 15.63% on golden-v0).
Heavy deps (`ocr` extra) are imported lazily in load() so base installs stay light.
"""

import os

from medilens_worker.ocr.gate import UNCLIP_CLEAN, quality_score, unclip_ratio
from medilens_worker.ocr.types import OcrBox

# Quality-gated detector unclip. OFF until ADR-0009 (R16-10) shows no subset regresses.
GATED_UNCLIP_DEFAULT = False


class EngineUnavailable(RuntimeError):
    pass


class PaddleVietOcrEngine:
    name = "paddle-vietocr"

    def __init__(self, gated_unclip: bool | None = None) -> None:
        if gated_unclip is None:
            flag = os.environ.get("MEDILENS_OCR_GATED_UNCLIP", "1" if GATED_UNCLIP_DEFAULT else "0")
            gated_unclip = flag == "1"
        self._gated = gated_unclip
        self._det = None
        self._det_clean = None  # unclip 2.0 detector, built only when gated
        self._rec = None

    def load(self) -> None:
        try:
            from paddleocr import PaddleOCR  # noqa: PLC0415
            from vietocr.tool.config import Cfg  # noqa: PLC0415
            from vietocr.tool.predictor import Predictor  # noqa: PLC0415

            self._det = PaddleOCR(lang="vi", use_angle_cls=False, show_log=False)
            if self._gated:
                self._det_clean = PaddleOCR(
                    lang="vi", use_angle_cls=False, show_log=False, det_db_unclip_ratio=UNCLIP_CLEAN
                )
            # The image bakes the merged config (VietOCR otherwise fetches its yml over HTTP on every load).
            baked = os.environ.get("VIETOCR_CONFIG")
            cfg = (
                Cfg.load_config_from_file(baked)
                if baked
                else Cfg.load_config_from_name("vgg_transformer")
            )
            cfg["device"] = "cpu"
            if weights := os.environ.get(
                "VIETOCR_WEIGHTS"
            ):  # local checksum-verified file; no weight-host contact
                cfg["weights"] = weights
            cfg["predictor"]["beamsearch"] = False
            cfg["cnn"]["pretrained"] = False
            self._rec = Predictor(cfg)
        except Exception as e:  # noqa: BLE001
            raise EngineUnavailable(type(e).__name__) from e

    def recognize(self, image: bytes) -> list[OcrBox]:
        import io  # noqa: PLC0415

        import numpy as np  # noqa: PLC0415
        from PIL import Image  # noqa: PLC0415

        from medilens_worker.intake.pixels import within_pixel_cap  # noqa: PLC0415

        if not within_pixel_cap(image):
            raise ValueError("image_too_large")  # before Image.open/convert decodes pixels
        if self._det is None:
            self.load()
        img = Image.open(io.BytesIO(image)).convert("RGB")
        bgr = np.asarray(img)[:, :, ::-1]
        det = self._det_clean if self._gated and self._clean(bgr) else self._det
        polys = det.ocr(bgr, rec=False, cls=False)[0] or []
        boxes = []
        for poly in polys:
            xs, ys = [p[0] for p in poly], [p[1] for p in poly]
            x0, y0 = max(0, int(min(xs)) - 2), max(0, int(min(ys)) - 2)
            x1, y1 = int(max(xs)) + 2, int(max(ys)) + 2
            boxes.append(OcrBox(self._rec.predict(img.crop((x0, y0, x1, y1))), x0, y0, x1, y1))
        return sorted(boxes, key=lambda b: (b.y0, b.x0))

    def _clean(self, bgr) -> bool:
        m = self._metrics_of(bgr)
        return unclip_ratio(quality_score(m), True, m.residual) == UNCLIP_CLEAN

    @staticmethod
    def _metrics_of(bgr):
        from medilens_worker.ocr.preprocess import measure  # noqa: PLC0415 (needs cv2)

        return measure(bgr)
