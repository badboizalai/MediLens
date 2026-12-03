"""S18-T177: PUT/GET round-trip of the 30 synthetic special-anatomy cases (tests/special-anatomy/cases.json).

Which values count as valid input is "expected per spec - pending CSO review"
(docs/ux/special-anatomy-spec.md, plan 27.6).
"""

import json
from pathlib import Path

import pytest

from tests.patient.conftest import Env

CASES = json.loads((Path(__file__).parents[4] / "tests/special-anatomy/cases.json").read_text())[
    "cases"
]


@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_case_anatomy_round_trips(env: Env, case: dict) -> None:
    url = f"/v1/profiles/{env.alice_profile}/anatomy"
    r = env.client.put(url, json=case["anatomy"])
    assert r.status_code == 200, r.text
    got = env.client.get(url).json()
    for key, items in case["anatomy"].items():
        assert len(got[key]) == len(items)
        for sent, stored in zip(items, got[key], strict=True):  # stored may add null optionals
            assert sent.items() <= stored.items()
