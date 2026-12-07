import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pipeline as p  # noqa: E402

FIX = p.HERE / "fixtures"


def test_refuses_real_data_paths():
    for bad in ("data/raw/x.jsonl", "ml/datasets/real/x.jsonl", "ml/eval/golden-v3/gold.jsonl"):
        with pytest.raises(p.DataPolicyError):
            p.check_path(p.REPO / bad)


def test_select_refuses_unconsented_donation():
    with pytest.raises(p.DataPolicyError):
        p.select([{"doc_id": "d", "source": "donation", "consented": True}])


def test_leakage_check_catches_overlap():
    with pytest.raises(p.DataPolicyError):
        p.check_leakage([{"doc_id": "x"}], [{"doc_id": "x"}])


def test_dry_run_manifest_and_determinism(tmp_path):
    m1 = p.run(FIX / "records.jsonl", FIX / "teacher_outputs.jsonl", tmp_path / "a")
    m2 = p.run(FIX / "records.jsonl", FIX / "teacher_outputs.jsonl", tmp_path / "b")
    assert m1 == m2
    assert m1["weights"] is None and m1["counts"]["test"] > 0
    assert 0.0 <= m1["metrics"]["field_f1"] <= 1.0
    assert json.loads((tmp_path / "a" / "run_manifest.json").read_text()) == m1
    assert (tmp_path / "a" / "MODEL_CARD.md").exists()
