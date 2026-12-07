"""Tests for break_even.py: arithmetic and edge cases."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))

import break_even as b  # noqa: E402

P = {
    "api_in_usd_per_mtok": 1.0,
    "api_out_usd_per_mtok": 5.0,
    "tokens_in_per_doc": 1000,
    "tokens_out_per_doc": 200,
    "gpu_usd_per_hour": 2.0,
    "gpu_seconds_per_doc": 36.0,
    "utilisation": 0.5,
    "idle_hours_per_month": 10,
    "ops_usd_per_month": 100,
}
# Cheap-to-run variant where self-host can win.
WIN = {**P, "gpu_seconds_per_doc": 0.18, "api_in_usd_per_mtok": 50.0}


def test_api_per_doc_and_monthly():
    assert b.api_per_doc(P) == pytest.approx(0.002)
    assert b.api_monthly(P, 1000) == pytest.approx(2.0)


def test_self_host_fixed_and_variable():
    # fixed = 100 + 2*10 = 120 ; variable = 2*36/3600/0.5 = 0.04 per doc
    assert b.self_host_monthly(P, 0) == pytest.approx(120.0)
    assert b.self_host_monthly(P, 100) == pytest.approx(124.0)


def test_never_breaks_even_when_variable_cost_exceeds_api():
    assert b.break_even_docs(P) is None  # 0.04/doc self-host > 0.002/doc API
    assert "NEVER" in b.report(P, [])


def test_break_even_value():
    # api/doc = 0.05+0.001 = 0.051 ; var = 2*0.18/3600/0.5 = 0.0002 ; F=120
    n = b.break_even_docs(WIN)
    assert n == pytest.approx(120 / (0.051 - 0.0002))
    assert b.api_monthly(WIN, n) == pytest.approx(b.self_host_monthly(WIN, n))


def test_zero_fixed_cost_breaks_even_at_zero():
    p = {**WIN, "idle_hours_per_month": 0, "ops_usd_per_month": 0}
    assert b.break_even_docs(p) == 0


def test_capacity_one_gpu():
    # 730h * 3600 * 0.5 / 36s = 36500 docs/month per GPU
    assert b.capacity_docs(P) == pytest.approx(36500)


def test_report_lists_verify_flags():
    assert "VERIFY" in b.report(WIN, ["gpu_usd_per_hour"])


def test_load_flags_verify(tmp_path):
    f = tmp_path / "i.json"
    f.write_text('{"x": {"value": 1, "source": "s", "date": "d", "verify": true}, "_note": "n"}')
    params, verify = b.load_inputs(f)
    assert params == {"x": 1} and verify == ["x"]


def test_load_rejects_missing_source(tmp_path):
    f = tmp_path / "i.json"
    f.write_text('{"x": {"value": 1}}')
    with pytest.raises(ValueError):
        b.load_inputs(f)


def test_shipped_inputs_load():
    params, _ = b.load_inputs(b.DEFAULT_INPUTS)
    assert b.break_even_docs(params) is not None
