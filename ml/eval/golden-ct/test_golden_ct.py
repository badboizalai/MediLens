import copy
import json
import sys
from pathlib import Path

import jsonschema
import yaml
from referencing import Registry, Resource

sys.path.insert(0, str(Path(__file__).parent))

from run_eval import echo_predict, evaluate, load  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
RECS = load(Path(__file__).parent / "golden.jsonl")
CODES = {
    r["region_code"]
    for r in yaml.safe_load((ROOT / "data/terminology/region-tree.v1.yaml").read_text("utf-8"))
}


def _validator():
    schemas = [
        json.loads((ROOT / "ml/schemas" / n).read_text("utf-8"))
        for n in ("common.v1.json", "ct_report.v1.json")
    ]
    reg = Registry().with_resources((s["$id"], Resource.from_contents(s)) for s in schemas)
    # Registry resolves the relative ref "common.v1.json" against the $id base URL.
    return jsonschema.Draft202012Validator(schemas[1], registry=reg)


def test_echo_stub_scores_perfect():
    rep = evaluate()
    assert rep["gold_docs"] >= 12
    assert rep["overall"]["f1"] == 1.0
    assert rep["region_accuracy"]["value"] == 1.0
    assert rep["citation_validity"]["value"] == 1.0


def test_wrong_region_lowers_scores():
    pred = [{"doc_id": r["doc_id"], "fields": copy.deepcopy(echo_predict(r))} for r in RECS]
    for f in pred[0]["fields"]["findings"]:
        f["region"]["region_code"] = "spleen"
    rep = evaluate(pred)
    assert rep["region_accuracy"]["value"] < 1.0
    assert rep["overall"]["f1"] < 1.0


def test_golden_is_valid_synthetic_and_faithful():
    v = _validator()
    assert {r["lang"] for r in RECS} == {"vi", "en"}
    assert any(f["assertion"] == "absent" for r in RECS for f in r["fields"]["findings"]) and any(
        f["assertion"] == "resected" for r in RECS for f in r["fields"]["findings"]
    )
    for r in RECS:
        assert "SYNTHETIC" in r["text"].upper() or "dữ liệu giả" in r["text"]
        v.validate(r["fields"])
        for f in r["fields"]["findings"]:
            assert f["text"]["source"]["quote"] in r["text"]
            code = f["region"]["region_code"]
            assert code is None or code in CODES
            m = f["measurement_text"]
            assert m is None or m in r["text"]  # quoted text only (BR-042)
