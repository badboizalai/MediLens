import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from run_fairness import max_gap, wilson  # noqa: E402


def test_max_gap_hand_checked():
    # a 45/50=90%, b 38/40=95%, c 1/1 ignored (n<30): gap = 5.0 pp, best b, worst a
    gap, best, worst = max_gap({"a": (45, 50), "b": (38, 40), "c": (1, 1)})
    assert (round(gap, 6), best, worst) == (5.0, "b", "a")


def test_max_gap_needs_two_cells():
    assert max_gap({"a": (30, 30), "b": (1, 2)}) is None


def test_wilson_known_value():
    lo, hi = wilson(50, 100)  # textbook: [0.404, 0.596]
    assert (round(lo, 3), round(hi, 3)) == (0.404, 0.596)
    assert wilson(0, 0) == (0.0, 1.0)
