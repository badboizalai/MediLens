import csv
from pathlib import Path

import yaml

TERM = Path(__file__).resolve().parents[2] / "data" / "terminology"
STATUSES = {"mapped", "unmapped", "out_of_scope"}
FORBIDDEN = {"volume", "volume_ml", "diameter", "size", "measurement"}  # BR-042


def _rows():
    lines = (TERM / "totalseg-region-map.v1.csv").read_text(encoding="utf-8").splitlines()
    return list(csv.DictReader(line for line in lines if not line.startswith("#")))


def _tree():
    data = yaml.safe_load((TERM / "region-tree.v1.yaml").read_text(encoding="utf-8"))
    return {r["region_code"]: r for r in data}


def test_columns_and_no_measurement_fields():
    cols = set(_rows()[0])
    assert cols == {"totalseg_label", "region_code", "laterality", "status", "note"}
    assert not cols & FORBIDDEN


def test_no_duplicate_labels():
    labels = [r["totalseg_label"] for r in _rows()]
    assert len(labels) == len(set(labels))


def test_status_and_mapped_has_code():
    for r in _rows():
        assert r["status"] in STATUSES, r
        assert bool(r["region_code"]) == (r["status"] == "mapped"), r
        if r["status"] != "mapped":
            assert r["note"], r  # unmapped rows must say why


def test_region_codes_exist_and_laterality_matches_tree():
    tree = _tree()
    for r in _rows():
        code = r["region_code"]
        if not code:
            continue
        assert code in tree, r
        want = tree[code]["laterality"]
        if want in {"midline", "bilateral"}:
            # sided labels (hip_left) may map onto a midline/bilateral region
            assert r["laterality"] in {want, "left", "right"}, r
        else:
            assert r["laterality"] == want, r


def test_total_task_has_no_heartchambers_labels():
    # chambers belong to the separate heartchambers_highres task (non-academic licence, G1-D)
    labels = {r["totalseg_label"] for r in _rows()}
    assert "heart" in labels
    assert not {x for x in labels if x.startswith("heart_") or x == "pulmonary_artery"}
