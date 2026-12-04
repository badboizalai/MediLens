"""Synthetic fixtures only; aggregates, no text."""

import json
import math
from pathlib import Path

import pytest
from drift_job import THRESHOLDS, evaluate, main, psi, render

FIX = Path(__file__).resolve().parents[1] / "fixtures"


def load(name):
    return json.loads((FIX / name).read_text())


def test_psi_identical_is_zero():
    assert psi({"a": 10, "b": 30}, {"a": 1, "b": 3}) == pytest.approx(0.0)


def test_psi_known_value():
    # p=(.5,.5) q=(.8,.2): (.8-.5)ln(1.6)+(.2-.5)ln(.4)
    expected = 0.3 * math.log(1.6) + (-0.3) * math.log(0.4)
    assert psi({"a": 50, "b": 50}, {"a": 80, "b": 20}) == pytest.approx(expected)


def test_psi_new_and_vanished_categories_are_finite_and_large():
    v = psi({"a": 100, "b": 100}, {"a": 100, "c": 100})
    assert math.isfinite(v) and v > 0.2


def test_psi_empty_input_raises():
    with pytest.raises(ValueError):
        psi({}, {"a": 1})
    with pytest.raises(ValueError):
        psi({"a": 0}, {"a": 1})


def test_stable_week_has_no_alerts():
    d = load("baseline_ok.json")
    assert evaluate(d["baseline"], d["current"]) == []


def test_drift_week_alerts_on_expected_signals():
    d = load("drift_alert.json")
    names = {a["signal"] for a in evaluate(d["baseline"], d["current"])}
    assert names == {"escalation_rate_tier_s", "mean_confidence", "psi_page_class"}


def test_delta_exactly_at_threshold_does_not_alert():
    d = load("baseline_ok.json")
    b, c = d["baseline"], d["current"]
    c["rates"]["user_correction_rate"] = 0.12 + THRESHOLDS["user_correction_rate"] - 1e-9
    assert evaluate(b, c) == []


def test_missing_signal_is_reported_not_crash():
    d = load("baseline_ok.json")
    del d["current"]["rates"]["tokens_per_doc"]
    assert any(a["signal"] == "tokens_per_doc" for a in evaluate(d["baseline"], d["current"]))


def test_report_has_no_free_text():
    d = load("drift_alert.json")
    d["current"]["distributions"]["page_class"]["Patient Nguyen Van Test"] = 5
    out = render(d["baseline"], d["current"], evaluate(d["baseline"], d["current"]))
    assert "Nguyen" not in out and "handwritten" not in out


def test_main_exit_codes(tmp_path):
    out = tmp_path / "r.md"
    assert main([str(FIX / "baseline_ok.json"), "--out", str(out)]) == 0
    assert main([str(FIX / "drift_alert.json"), "--out", str(out)]) == 1
    assert "ALERT" in out.read_text()
