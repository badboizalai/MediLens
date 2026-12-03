import importlib.util
from pathlib import Path

import pytest

_spec = importlib.util.spec_from_file_location(
    "kappa_tool", Path(__file__).resolve().parents[2] / "tools/annotation/kappa.py"
)
k = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(k)


def pairs(yy, yn, ny, nn):
    return [("y", "y")] * yy + [("y", "n")] * yn + [("n", "y")] * ny + [("n", "n")] * nn


def row(i, a, b, t="t"):
    return {"item_id": i, "label_type": t, "annotator_a": a, "annotator_b": b}


def test_textbook_example():
    # Wikipedia: 20/5/10/15 -> p_o 0.7, p_e 0.5, kappa 0.4
    n, po, pe, kap = k.kappa(pairs(20, 5, 10, 15))
    assert (n, po, pe) == (50, 0.7, 0.5)
    assert kap == pytest.approx(0.4)


def test_perfect_agreement():
    assert k.kappa(pairs(10, 0, 0, 10))[3] == pytest.approx(1.0)


def test_chance_level_is_zero():
    assert k.kappa(pairs(5, 5, 5, 5))[3] == pytest.approx(0.0)


def test_degenerate_pe_one_is_undefined_and_not_a_pass():
    assert k.kappa(pairs(10, 0, 0, 0))[3] is None
    res = k.analyse([row(f"i{i}", "y", "y") for i in range(5)])
    assert res["types"]["t"]["degenerate"] and not res["pass"]


def test_single_labelled_items_reported_and_excluded():
    rows = [row("i1", "y", "y"), row("i2", "n", "n"), row("i3", "y", ""), row("i4", "", "n")]
    t = k.analyse(rows)["types"]["t"]
    assert t["n"] == 2 and t["single_labelled"] == ["i3", "i4"]
    assert t["kappa"] == pytest.approx(1.0) and t["pass"]


def test_overall_fails_if_any_type_fails(tmp_path, capsys):
    lines = ["item_id,label_type,annotator_a,annotator_b"]
    lines += [f"a{i},good,{x},{x}" for i, x in enumerate("yynn")]
    lines += [f"b{i},bad,{x},{y}" for i, (x, y) in enumerate(zip("yynn", "ynyn", strict=True))]
    f = tmp_path / "x.csv"
    f.write_text("\n".join(lines))
    assert k.main([str(f)]) == 1
    assert "OVERALL" in capsys.readouterr().out
