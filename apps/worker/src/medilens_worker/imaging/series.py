"""Read a CT series, order its slices, report gaps. Metadata only (no pixel decoding)."""

from __future__ import annotations

import os
import statistics
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import pydicom
from pydicom.dataset import Dataset
from pydicom.uid import UncompressedTransferSyntaxes

MAX_SLICES = 2000
SPACING_TOL = 0.1  # relative; per-slice spacing beyond this from the median is inconsistent
POS_TOL = 1e-3  # mm


class CtDisabledError(RuntimeError):
    """CT features are off (WORKER_CT_ENABLED != "true")."""


class SeriesError(ValueError):
    """Input is not a single, usable CT series."""


@dataclass(frozen=True)
class SeriesInfo:
    series_uid: str
    count: int
    rows: int
    columns: int
    pixel_spacing: tuple[float, float]
    slice_thickness: float | None
    slice_spacing: float | None  # median gap along the normal; None when ordered by InstanceNumber
    ordered_by: Literal["position", "instance_number"]
    ordered_sop_uids: tuple[str, ...]
    ordered_indices: tuple[int, ...]  # positions in the input, in slice order
    duplicates: int
    missing: int
    uniform_spacing: bool


def ct_enabled() -> bool:
    return os.environ.get("WORKER_CT_ENABLED", "").lower() == "true"


def require_ct_enabled() -> None:
    if not ct_enabled():
        raise CtDisabledError("CT features are disabled")


def _load(src: Dataset | str | Path) -> Dataset:
    if isinstance(src, Dataset):
        ds = src
    else:
        try:
            ds = pydicom.dcmread(src, stop_before_pixels=True)
            ds.walk(lambda *_: None)  # force pydicom's lazy element parsing to fail here
        except Exception as exc:  # untrusted bytes: any parser error is bad input, not a bug
            raise SeriesError("unreadable DICOM input") from exc
    ts = getattr(getattr(ds, "file_meta", None), "TransferSyntaxUID", None)
    if ts is not None and ts not in UncompressedTransferSyntaxes:
        raise SeriesError("unsupported transfer syntax")
    return ds


def _projection(ds: Dataset) -> float:
    r = [float(v) for v in ds.ImageOrientationPatient]
    row, col = r[:3], r[3:]
    n = (
        row[1] * col[2] - row[2] * col[1],
        row[2] * col[0] - row[0] * col[2],
        row[0] * col[1] - row[1] * col[0],
    )
    return sum(a * float(b) for a, b in zip(n, ds.ImagePositionPatient, strict=True))


def read_ct_series(
    sources: Iterable[Dataset | str | Path], *, max_slices: int = MAX_SLICES
) -> SeriesInfo:
    """Order and summarise one CT series. Raises CtDisabledError, SeriesError."""
    try:
        return _read(sources, max_slices)
    except SeriesError:
        raise
    except (AttributeError, TypeError, ValueError, IndexError, KeyError):
        # generic on purpose: never echo tag values from untrusted files
        raise SeriesError("malformed or incomplete DICOM series") from None


def _read(sources: Iterable[Dataset | str | Path], max_slices: int) -> SeriesInfo:
    require_ct_enabled()
    srcs = list(sources)
    if not srcs:
        raise SeriesError("no slices")
    if len(srcs) > max_slices:
        raise SeriesError(f"too many slices: {len(srcs)} > {max_slices}")
    dss = [_load(s) for s in srcs]
    if any(getattr(d, "Modality", None) != "CT" for d in dss):
        raise SeriesError("not a CT series")
    uids = {getattr(d, "SeriesInstanceUID", None) for d in dss}
    if len(uids) != 1 or None in uids:
        raise SeriesError("mixed or missing SeriesInstanceUID")
    positional = all(
        hasattr(d, "ImagePositionPatient") and hasattr(d, "ImageOrientationPatient") for d in dss
    )

    def geometry(d: Dataset) -> tuple:
        iop = tuple(round(float(v), 4) for v in d.ImageOrientationPatient) if positional else ()
        return (d.Rows, d.Columns, tuple(map(float, d.PixelSpacing)), iop)

    if len({geometry(d) for d in dss}) != 1:
        raise SeriesError("inconsistent slice geometry")
    if positional:
        keyed = sorted(((_projection(d), i, d) for i, d in enumerate(dss)), key=lambda t: t[0])
    else:  # shortcut: no spacing/gap checks without positions; upgrade if such series appear
        keyed = sorted(
            ((float(d.InstanceNumber), i, d) for i, d in enumerate(dss)), key=lambda t: t[0]
        )

    kept: list[tuple[float, int, Dataset]] = []
    duplicates = 0
    seen_sops: set[str] = set()
    for pos, i, d in keyed:
        if d.SOPInstanceUID in seen_sops or (kept and abs(pos - kept[-1][0]) <= POS_TOL):
            duplicates += 1
            continue
        seen_sops.add(d.SOPInstanceUID)
        kept.append((pos, i, d))

    missing, uniform, spacing = 0, True, None
    if positional and len(kept) > 1:
        gaps = [b[0] - a[0] for a, b in zip(kept, kept[1:], strict=False)]
        spacing = statistics.median(gaps)
        for g in gaps:
            k = max(1, round(g / spacing))
            missing += k - 1
            uniform &= abs(g / k - spacing) <= SPACING_TOL * spacing
    first = kept[0][2]
    thickness = getattr(first, "SliceThickness", None)
    return SeriesInfo(
        series_uid=str(first.SeriesInstanceUID),
        count=len(kept),
        rows=int(first.Rows),
        columns=int(first.Columns),
        pixel_spacing=(float(first.PixelSpacing[0]), float(first.PixelSpacing[1])),
        slice_thickness=None if thickness is None else float(thickness),
        slice_spacing=spacing,
        ordered_by="position" if positional else "instance_number",
        ordered_sop_uids=tuple(str(d.SOPInstanceUID) for _, _, d in kept),
        ordered_indices=tuple(i for _, i, _ in kept),
        duplicates=duplicates,
        missing=missing,
        uniform_spacing=uniform,
    )
