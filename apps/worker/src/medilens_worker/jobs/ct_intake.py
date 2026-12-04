"""`ct.intake`: wires intake/ct_zip.py and imaging/deid.py for one uploaded CT ZIP (R9-F1).

Persists the de-identified slices (R10-02) to `ct/{document_id}/slices/NNNNN.dcm` in the processed
bucket (never `quarantine/`; the original upload is untouched). If an injected segmenter yields real
meshes, `ct/{document_id}/mesh.glb` is stored and the manifest sink gets
{"mesh_regions", "provenance": "segmentation"}; stub, failed or absent segmentation writes no
manifest (HZ-036). Outcome is `ct/{document_id}/status.json`. Retries overwrite the same keys.
Failures carry stable reason codes only: no tag values, entry names or messages.
"""

import io
import json
import os
import struct
import tempfile
from collections.abc import Callable, Mapping
from pathlib import Path

from pydicom import dcmread

from medilens_worker.imaging.deid import BurnedInOcr, DeidRejected, deidentify
from medilens_worker.imaging.segment import (
    CtDisabledError,
    Segmenter,
    load_region_map,
    run_segmentation,
)
from medilens_worker.imaging.series import SeriesError, read_ct_series
from medilens_worker.intake.ct_zip import extract_ct_zip
from medilens_worker.ocr.service import PageStore
from medilens_worker.pipeline.state import NonRetryable

# shortcut: no burned-in OCR engine yet, so deid's strict mode rejects every slice with
# deid_ocr_not_checked (fails closed); plug a real BurnedInOcr in here before CT leaves the flag.
BURNED_IN_OCR: BurnedInOcr | None = None


ManifestSink = Callable[[str, dict], None]  # (document_id, manifest) -> idempotent write


def _glb_regions(glb: bytes) -> list[str]:
    n = struct.unpack("<I", glb[12:16])[0]  # first chunk is JSON
    return sorted(node["name"] for node in json.loads(glb[20 : 20 + n])["nodes"])


def _segment(
    document_id: str,
    deid_dir: Path,
    spacing: tuple[float, float, float],
    segmenter: Segmenter | None,
    sink: ManifestSink | None,
    store: PageStore,
) -> str:
    """Returns a stable status; only real, mapped segmentation ever reaches the manifest sink."""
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
    if sink is None:
        raise RuntimeError("ct_manifest_sink_missing")  # config error: retried, then DLQ
    store.save_ct(document_id, "mesh.glb", glb)
    # Not confirmed here: the user confirms the run in review before findings link to it (BR-044).
    sink(
        document_id,
        {
            "mesh_regions": regions,
            "provenance": "segmentation",
            "model": res.model,
            "version": res.version,
        },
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
    sink: ManifestSink | None = None,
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
    source = io.BytesIO(store.read_upload(key))
    with tempfile.TemporaryDirectory() as tmp:
        paths = extract_ct_zip(source, Path(tmp))  # CtZipRejected: stable ct_* reason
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
        status = _segment(document_id, deid_dir, spacing, segmenter, sink, store)
    store.save_ct(
        document_id,
        "status.json",
        json.dumps({"slices": len(slices), "segmentation": status}).encode(),
    )
    return len(slices)
