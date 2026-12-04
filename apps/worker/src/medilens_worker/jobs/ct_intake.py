"""`ct.intake`: wires intake/ct_zip.py and imaging/deid.py for one uploaded CT ZIP (R9-F1).

Persists nothing: the de-identified slices stay in memory and are dropped here. Storing them is
the next step. Failures carry stable reason codes only: no tag values, entry names or messages.
"""

import io
import os
import tempfile
from collections.abc import Mapping
from importlib.util import find_spec
from pathlib import Path

from pydicom import dcmread

from medilens_worker.imaging.burned_in import PixelBurnedInOcr
from medilens_worker.imaging.deid import BurnedInOcr, DeidRejected, deidentify
from medilens_worker.imaging.segment import CtDisabledError
from medilens_worker.imaging.series import SeriesError, read_ct_series
from medilens_worker.intake.ct_zip import extract_ct_zip
from medilens_worker.ocr.service import PageStore
from medilens_worker.pipeline.state import NonRetryable

# Pixel OCR on every slice when the `ocr` extra is installed; otherwise None -> StubOcr ->
# deid_ocr_not_checked, so every slice is still rejected (fail closed).
BURNED_IN_OCR: BurnedInOcr | None = PixelBurnedInOcr() if find_spec("paddleocr") else None


class CtIntakeRejected(NonRetryable):
    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


def run_ct_intake(document_id: str, message: Mapping[str, object], store: PageStore) -> int:
    """Returns the number of slices that passed de-identification."""
    if os.environ.get("WORKER_CT_ENABLED", "false").lower() != "true":
        raise CtDisabledError("CT pipeline disabled (WORKER_CT_ENABLED)")
    key = message.get("storageKey")
    if not isinstance(key, str) or not key.startswith("quarantine/") or ".." in key:
        raise CtIntakeRejected("raw_key_missing")
    salt = os.environ.get("WORKER_CT_DEID_SALT", "").encode()
    if not salt:
        raise RuntimeError("ct_deid_salt_missing")  # config error: retried, then DLQ
    # shortcut: the whole ZIP (<= 1 GiB) is read into memory; stream to a temp file when needed
    source = io.BytesIO(store.read_upload(key))
    with tempfile.TemporaryDirectory() as tmp:
        paths = extract_ct_zip(source, Path(tmp))  # CtZipRejected: stable ct_* reason
        if paths:
            try:
                read_ct_series(paths)
            except SeriesError:
                raise CtIntakeRejected("ct_invalid_series") from None
        try:
            slices = [deidentify(dcmread(p), salt, BURNED_IN_OCR) for p in paths]
        except DeidRejected as e:
            raise CtIntakeRejected(f"deid_{e.reason.value.lower()}") from None
        except Exception:  # truncated/garbled files: never echo parser messages
            raise CtIntakeRejected("ct_not_dicom") from None
    if not slices:
        raise CtIntakeRejected("ct_empty_series")
    return len(slices)
