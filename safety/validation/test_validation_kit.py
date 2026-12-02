import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from kappa_report import report  # noqa: E402
from sample_manifest import sample  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]


def _sheet(vals):
    return {
        f"d{i}": {"q1_region_correct": v, "q2_wording_safe": "yes", "q3_br042_violation": "no"}
        for i, v in enumerate(vals)
    }


def test_kappa_hand_computed():
    # A: 7 yes, 3 no. B differs on d6 and d9. po = 0.8; both marginals .7/.3
    # pe = .49 + .09 = .58; kappa = (.8 - .58) / (1 - .58) = .22 / .42
    a = _sheet(["yes"] * 7 + ["no"] * 3)
    b = _sheet(["yes"] * 6 + ["no", "no", "no", "yes"])
    n, k, bad = report(a, b)["q1_region_correct"]
    assert n == 10 and bad == ["d6", "d9"]
    assert abs(k - 0.22 / 0.42) < 1e-9
    assert report(a, b)["q3_br042_violation"] == (10, 1.0, [])


def test_manifest_stratified_and_reproducible():
    rows = [json.loads(x) for x in (ROOT / "ml/eval/golden-v2/docs.jsonl").read_text().splitlines()]
    ids = sample(rows)
    assert len(ids) == len(set(ids)) == 100 and ids == sample(rows)
    assert (Path(__file__).parent / "manifest.txt").read_text().split() == ids
