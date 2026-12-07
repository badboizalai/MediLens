from bakeoff.bootstrap import paired_bootstrap


def _row(doc, edits, chars=100, variant="clean"):
    return {
        "doc_id": doc,
        "variant": variant,
        "lang": "vi",
        "unit": "dental",
        "quality": "good",
        "edits": edits,
        "chars": chars,
    }


def test_identical_runs_have_zero_diff_and_same_seed_is_reproducible():
    rows = [_row(f"d{i}", i % 5) for i in range(20)]
    r1 = paired_bootstrap(rows, rows, n=50, seed=1)
    assert r1["overall"]["diff"] == (0.0, 0.0, 0.0)
    assert r1 == paired_bootstrap(rows, rows, n=50, seed=1)


def test_consistent_gain_has_negative_interval():
    base = [_row(f"d{i}", 10) for i in range(30)]
    alt = [_row(f"d{i}", 5) for i in range(30)]
    d = paired_bootstrap(base, alt, n=100, seed=1)["overall"]["diff"]
    assert d[0] == -5.0 and d[2] < 0
