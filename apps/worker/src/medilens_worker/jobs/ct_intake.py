"""`ct.intake`: wires intake/ct_zip.py and imaging/deid.py for one uploaded CT ZIP (R9-F1).

Persists the de-identified slices (R10-02) to `ct/{document_id}/slices/NNNNN.dcm` in the processed
bucket (never `quarantine/`; the original upload is untouched). If an injected segmenter yields real
meshes, `ct/{document_id}/mesh.glb` and `manifest.json` ({"mesh_regions", "provenance":
"segmentation", "model", "version"}) are stored; stub, failed or absent segmentation writes no
manifest (HZ-036). The worker never writes the DB; after storing the manifest it emits `ct.mesh_ready` (R10-02b) and the API ingests it. Outcome is `ct/{document_id}/status.json`. Retries overwrite the same keys.
Failures carry stable reason codes only: no tag values, entry names or messages.
"""

import io
import json
import os
import struct
import tempfile
from collections.abc import Mapping
from importlib.util import find_spec
from pathlib import Path

from pydicom import dcmread

from medilens_worker.imaging.burned_in import PixelBurnedInOcr
from medilens_worker.imaging.deid import BurnedInOcr, DeidRejected, deidentify
from medilens_worker.imaging.segment import (
    CtDisabledError,
    Segmenter,
    load_region_map,
    run_segmentation,
)
from medilens_worker.imaging.series import SeriesError, read_ct_series
from medilens_worker.intake.ct_zip import Verdict, extract_ct_zip
from medilens_worker.intake.validate import Rejected, scan_gate
from medilens_worker.ocr.service import PageStore
from medilens_worker.pipeline.state import NonRetryable
from medilens_worker.queue.events import EventSink

# Pixel OCR on every slice when the `ocr` extra is installed; otherwise None -> StubOcr ->
# deid_ocr_not_checked, so every slice is still rejected (fail closed).
BURNED_IN_OCR: BurnedInOcr | None = PixelBurnedInOcr() if find_spec("paddleocr") else None


def _glb_regions(glb: bytes) -> list[str]:
    n = struct.unpack("<I", glb[12:16])[0]  # first chunk is JSON
    return sorted(node["name"] for node in json.loads(glb[20 : 20 + n])["nodes"])


def _segment(
    document_id: str,
    deid_dir: Path,
    spacing: tuple[float, float, float],
    segmenter: Segmenter | None,
    store: PageStore,
    emit: EventSink | None = None,
) -> str:
    """Returns a stable status; only real, mapped segmentation ever writes the manifest."""
    if segmenter is None:
        return "segmentation_unavailable"
    try:
        from medilens_worker.imaging.mesh import mask_to_glb  # `imaging` extra

        res = run_segmentation(segmenter, deid_dir)  # raises on stub output (HZ-036)
        known = set(load_region_map().values())
        glb = mask_to_glb({c: m for c, m in res.masks.items() if c in known}, spacing)
        regions = _glb_regions(glb)
    except Exception:  # unavailable/failed/stub/no mesh: type and message may hold paths
        return "segmentation_failed"
    if not regions:
        return "segmentation_failed"
    store.save_ct(document_id, "mesh.glb", glb)
    # Not confirmed here: the user confirms the run in review before findings link to it (BR-044).
    manifest = {
        "mesh_regions": regions,
        "provenance": "segmentation",
        "model": res.model,
        "version": res.version,
    }
    store.save_ct(document_id, "manifest.json", json.dumps(manifest).encode())
    if emit is not None:  # the API ingests the manifest; ids and key only
        emit(
            {
                "event": "ct.mesh_ready",
                "version": 1,
                "documentId": document_id,
                "manifestKey": f"ct/{document_id}/manifest.json",
            }
        )
    return "segmented"


class CtIntakeRejected(NonRetryable):
    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


def run_ct_intake(
    document_id: str,
    message: Mapping[str, object],
    store: PageStore,
    segmenter: Segmenter | None = None,
    emit: EventSink | None = None,
) -> int:
    """Returns the number of slices that passed de-identification (and were stored)."""
    if os.environ.get("WORKER_CT_ENABLED", "false").lower() != "true":
        raise CtDisabledError("CT pipeline disabled (WORKER_CT_ENABLED)")
    key = message.get("storageKey")
    if not isinstance(key, str) or not key.startswith("quarantine/") or ".." in key:
        raise CtIntakeRejected("raw_key_missing")
    salt = os.environ.get("WORKER_CT_DEID_SALT", "").encode()
    if not salt:
        raise RuntimeError("ct_deid_salt_missing")  # config error: retried, then DLQ
    # shortcut: the whole ZIP (<= 1 GiB) is read into memory; stream to a temp file when needed
    _, scan, version_id = store.upload_info(key)
    if not version_id:  # SEC-AP-07a: cannot pin what was checked, so refuse
        raise CtIntakeRejected("object_version_missing")
    try:  # same gate as validate_upload; ScanPending (retryable) propagates
        scan_gate(scan, os.environ.get("WORKER_REQUIRE_MALWARE_SCAN") == "true")
    except Rejected as e:
        raise CtIntakeRejected(e.reason) from None
    source = io.BytesIO(store.read_upload(key, version_id))
    with tempfile.TemporaryDirectory() as tmp:
        # the S3 tag is the scanner verdict; the sync stub would reject every gated upload
        verdict: Verdict = "clean" if scan == "NO_THREATS_FOUND" else "unscanned"
        paths = extract_ct_zip(
            source, Path(tmp), scan=lambda _: verdict
        )  # CtZipRejected: stable ct_* reason
        info = None
        if paths:
            try:
                info = read_ct_series(paths)
            except SeriesError:
                raise CtIntakeRejected("ct_invalid_series") from None
        try:
            slices = [deidentify(dcmread(p), salt, BURNED_IN_OCR) for p in paths]
        except DeidRejected as e:
            raise CtIntakeRejected(f"deid_{e.reason.value.lower()}") from None
        except Exception:  # truncated/garbled files: never echo parser messages
            raise CtIntakeRejected("ct_not_dicom") from None
        if not slices or info is None:
            raise CtIntakeRejected("ct_empty_series")
        deid_dir = Path(tmp, "deid")
        deid_dir.mkdir()
        for n, i in enumerate(info.ordered_indices):
            path = deid_dir / f"{n:05d}.dcm"
            slices[i].save_as(path, enforce_file_format=True)
            store.save_ct(document_id, f"slices/{path.name}", path.read_bytes())
        # shortcut: array axes assumed (slice, row, col); fix with the real NIfTI loader (T212 gap)
        spacing = (
            info.slice_spacing or info.slice_thickness or 1.0,
            info.pixel_spacing[0],
            info.pixel_spacing[1],
        )
        status = _segment(document_id, deid_dir, spacing, segmenter, store, emit)
    store.save_ct(
        document_id,
        "status.json",
        json.dumps({"slices": len(slices), "segmentation": status}).encode(),
    )
    return len(slices)
