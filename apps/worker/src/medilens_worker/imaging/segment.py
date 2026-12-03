"""CT segmentation step (S22-T212): interface + stub; real GPU run is a gap.

BR-042: masks only feed illustrative meshes. No measurements, volumes or
findings are computed or returned. Never log paths or patient metadata (PHI).
"""

from __future__ import annotations

import csv
import os
import shutil
import subprocess
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

_REGION_MAP = Path(__file__).resolve().parents[5] / "data/terminology/totalseg-region-map.v1.csv"


class CtDisabledError(RuntimeError):
    """WORKER_CT_ENABLED is not 'true'."""


class StubOutputRefusedError(RuntimeError):
    """Stub segmenter output refused outside tests (HZ-036)."""


class SegmenterUnavailableError(RuntimeError):
    """Segmentation binary missing or run failed."""


@dataclass(frozen=True)
class SegmentationResult:
    # segmenter: label -> path; after run_segmentation: region_code -> [paths]
    masks: Mapping[str, str | list[str]]
    model: str
    version: str
    stub: bool = False  # HZ-036: downstream must refuse stub output outside tests
    meta: dict[str, str] = field(default_factory=dict)


class Segmenter(Protocol):
    def segment(self, volume: Path, task: str = "total") -> SegmentationResult: ...


class StubSegmenter:
    """Deterministic synthetic output. Never real."""

    def segment(self, volume: Path, task: str = "total") -> SegmentationResult:
        labels = ("spleen", "liver", "unknown_label")
        masks = {label: f"stub://{task}/{label}.nii.gz" for label in labels}
        return SegmentationResult(masks, model="stub", version="0", stub=True)


class TotalSegmentatorCli:
    """Sketch. Real run needs the GPU worker (S22-T213) + weights licence (LIC-015 VERIFY).

    Not executed in tests. Flags VERIFY against the installed version.
    """

    def __init__(
        self, binary: str = "TotalSegmentator", timeout_s: int = 1800, version: str = "unknown"
    ):
        self.binary, self.timeout_s, self.version = binary, timeout_s, version

    def command(self, volume: Path, out_dir: Path, task: str) -> list[str]:
        # VERIFY: -i/-o/--task/--fast flags
        return [self.binary, "-i", str(volume), "-o", str(out_dir), "--task", task, "--fast"]

    def segment(
        self, volume: Path, task: str = "total", out_dir: Path | None = None
    ) -> SegmentationResult:
        if shutil.which(self.binary) is None:
            raise SegmenterUnavailableError(f"{self.binary} not found on PATH")
        out = out_dir or volume.parent / "seg"
        try:
            subprocess.run(  # noqa: S603 - fixed argv, no shell
                self.command(volume, out, task),
                check=True,
                timeout=self.timeout_s,
                capture_output=True,
            )
        except (subprocess.SubprocessError, OSError) as e:
            # type only: stderr may contain paths/PHI
            raise SegmenterUnavailableError(f"segmentation failed: {type(e).__name__}") from None
        masks = {p.name.removesuffix(".nii.gz"): str(p) for p in sorted(out.glob("*.nii.gz"))}
        return SegmentationResult(masks, model="TotalSegmentator", version=self.version)


def load_region_map(path: Path = _REGION_MAP) -> dict[str, str]:
    # shortcut: repo-relative path, works from a checkout only; ship the CSV with the image later
    with path.open(newline="") as f:
        rows = csv.DictReader(line for line in f if not line.startswith("#"))
        return {r["totalseg_label"]: r["region_code"] for r in rows if r["status"] == "mapped"}


def run_segmentation(
    segmenter: Segmenter, volume: Path, task: str = "total", allow_stub: bool = False
) -> SegmentationResult:
    """Flag-gated step; masks grouped by region_code (many labels -> one region), unmapped dropped."""
    if os.environ.get("WORKER_CT_ENABLED", "false").lower() != "true":
        raise CtDisabledError("CT pipeline disabled (WORKER_CT_ENABLED)")
    res = segmenter.segment(volume, task)
    if res.stub and not allow_stub:
        raise StubOutputRefusedError("stub segmentation output refused (HZ-036)")
    rmap = load_region_map()
    masks: dict[str, list[str]] = {}
    for label, path in res.masks.items():
        if label in rmap:
            masks.setdefault(rmap[label], []).append(str(path))
    return SegmentationResult(masks, res.model, res.version, res.stub, res.meta)
