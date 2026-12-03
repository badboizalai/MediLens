import csv
from pathlib import Path

import pytest
from medilens_worker.imaging.segment import (
    CtDisabledError,
    SegmenterUnavailableError,
    StubSegmenter,
    TotalSegmentatorCli,
    load_region_map,
    run_segmentation,
)

CSV = Path(__file__).resolve().parents[4] / "data/terminology/totalseg-region-map.v1.csv"


def test_flag_off_refused(monkeypatch):
    monkeypatch.delenv("WORKER_CT_ENABLED", raising=False)
    with pytest.raises(CtDisabledError):
        run_segmentation(StubSegmenter(), Path("v.nii.gz"))


def test_stub_marked_and_mapped_with_real_csv(monkeypatch):
    monkeypatch.setenv("WORKER_CT_ENABLED", "true")
    res = run_segmentation(StubSegmenter(), Path("v.nii.gz"))
    assert res.stub is True and res.model == "stub"
    assert "unknown_label" not in res.masks  # unmapped dropped
    assert res.masks and all(v.startswith("stub://") for v in res.masks.values())
    assert run_segmentation(StubSegmenter(), Path("v.nii.gz")) == res  # deterministic


def test_region_map_drops_unmapped_and_out_of_scope():
    rows = csv.DictReader(line for line in CSV.open() if not line.startswith("#"))
    skipped = {r["totalseg_label"] for r in rows if r["status"] != "mapped"}
    m = load_region_map()
    assert m and skipped and not skipped & m.keys()


def test_cli_command_and_missing_binary():
    cli = TotalSegmentatorCli(binary="definitely-not-installed-xyz")
    cmd = cli.command(Path("in"), Path("out"), "total")
    assert cmd[1:] == ["-i", "in", "-o", "out", "--task", "total", "--fast"]
    with pytest.raises(SegmenterUnavailableError):
        cli.segment(Path("in"))
