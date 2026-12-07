import json

import model_bakeoff as mb
import pytest

Q = {"page": 1, "quote": "Phổi phải"}


def gold_rec(doc_id):
    return {
        "doc_id": doc_id,
        "unit": "respiratory",
        "fields": {
            "diagnoses": [
                {
                    "site": {"value": "Phổi phải", "confidence": 1.0, "source": Q},
                    "region": {"region_code": "lung_r", "confidence": 1.0},
                }
            ]
        },
    }


def write_jsonl(path, rows):
    path.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")


def res(f1=0.9, ra=0.9, cv=1.0, cost=0.01, lat=1000):
    return {
        "metrics": {"field_f1": f1, "region_accuracy": ra, "citation_validity": cv},
        "cost_per_doc": cost,
        "p95_latency_ms": lat,
    }


TOL = {"field_f1": 0.01, "region_accuracy": 0.01, "citation_validity": 0.0}


def test_p95_nearest_rank():
    assert mb.p95([]) is None
    assert mb.p95(list(range(1, 101))) == 95
    assert mb.p95([7]) == 7


def test_decide_promotes_when_cheaper_and_within_tolerance():
    ok, why = mb.decide(res(), res(f1=0.895, cost=0.005), TOL)
    assert ok and why == []


def test_decide_quality_drop_beyond_tolerance_holds():
    ok, why = mb.decide(res(), res(f1=0.85, cost=0.001), TOL)
    assert not ok and "field_f1" in why[0]


def test_decide_safety_ignores_tolerance():
    ok, why = mb.decide(res(), res(cv=0.99, cost=0.001), {**TOL, "citation_validity": 0.5})
    assert not ok and "SAFETY" in why[0]


def test_decide_needs_cost_or_latency_win():
    assert not mb.decide(res(), res(), TOL)[0]  # equal
    assert mb.decide(res(), res(lat=500), TOL)[0]  # latency only
    assert not mb.decide(res(), res(cost=None, lat=None), TOL)[0]  # unknown


def test_cost_per_doc_and_price_validation():
    price = {
        "in_usd_per_mtok": {"value": 1.0, "source": "s", "date": "d", "verify": True},
        "out_usd_per_mtok": {"value": 5.0, "source": "s", "date": "d"},
    }
    rows = [{"tokens_in": 1_000_000, "tokens_out": 0}, {"tokens_in": 0, "tokens_out": 1_000_000}]
    assert mb.cost_per_doc(rows, price) == pytest.approx(3.0)
    assert mb.cost_per_doc(rows, None) is None
    assert mb.cost_per_doc([{"doc_id": "x"}], price) is None
    with pytest.raises(ValueError):
        mb.cost_per_doc(rows, {**price, "in_usd_per_mtok": {"value": 1.0}})


def test_end_to_end_missing_outputs_fail_and_recorded_loading(tmp_path):
    gold = [gold_rec("d1"), gold_rec("d2")]
    write_jsonl(tmp_path / "gold.jsonl", gold)
    good = [{**g, "latency_ms": 100, "tokens_in": 10, "tokens_out": 10} for g in gold]
    write_jsonl(tmp_path / "good.jsonl", good)
    write_jsonl(tmp_path / "partial.jsonl", good[:1])  # d2 missing
    price = {
        "in_usd_per_mtok": {"value": 1.0, "source": "s", "date": "d"},
        "out_usd_per_mtok": {"value": 1.0, "source": "s", "date": "d"},
    }
    cfg = {
        "gold": "gold.jsonl",
        "champion": "champ",
        "tolerance": {"field_f1": 0.01},
        "candidates": [
            {"id": "champ", "kind": "stub"},
            {"id": "good", "kind": "recorded", "outputs": "good.jsonl", "price": price},
            {"id": "partial", "kind": "recorded", "outputs": "partial.jsonl", "price": price},
        ],
    }
    (tmp_path / "cfg.json").write_text(json.dumps(cfg))
    rep = mb.run(tmp_path / "cfg.json")
    by = {r["id"]: r for r in rep["results"]}
    assert by["good"]["metrics"]["field_f1"] == 1.0
    assert by["good"]["p95_latency_ms"] == 100
    assert by["partial"]["missing_docs"] == 1
    assert by["partial"]["metrics"]["field_f1"] < 1.0
    assert by["partial"]["verdict"] == "HOLD"
    assert by["champ"]["verdict"] == "champion"
    md = mb.to_markdown(rep)
    assert "| good |" in md and "HOLD" in md
