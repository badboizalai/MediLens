import csv
import json
import re
from collections import Counter
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from synth_gen import golden_v3

ML = Path(__file__).resolve().parents[3]
TERM = ML.parent / "data" / "terminology"
COMMITTED = ML / "eval" / "golden-v3"
FORBIDDEN = re.compile(r"prognos|survival|tiên lượng|sống (còn|thêm)|\b[A-TV-Z]\d{2}(\.\d{1,2})?\b")


@pytest.fixture(scope="module")
def built():
    return golden_v3.build_all()


@pytest.fixture(scope="module")
def gold(built):
    return [json.loads(x) for x in built["gold.jsonl"].splitlines()]


def _validators():
    docs = {
        p.stem: json.loads(p.read_text(encoding="utf-8")) for p in (ML / "schemas").glob("*.json")
    }
    reg = Registry().with_resources(
        (d["$id"], Resource.from_contents(d)) for d in docs.values() if "$id" in d
    )
    return {u: Draft202012Validator(docs[f"{u}.v1"], registry=reg) for u in golden_v3.UNITS}


def test_200_per_unit_validates_and_strata(gold):
    assert Counter(r["unit"] for r in gold) == {"respiratory": 200, "kidney_urology": 200}
    assert len({r["doc_id"] for r in gold}) == 400
    v = _validators()
    for r in gold:
        assert not list(v[r["unit"]].iter_errors(r["fields"])), r["doc_id"]
    for unit in golden_v3.UNITS:
        rs = [r["strata"] for r in gold if r["unit"] == unit]
        assert Counter(s["lang"] for s in rs) == {"vi": 140, "en": 60}
        assert Counter(s["noise"] for s in rs) == {"clean": 100, "light": 70, "heavy": 30}


def test_existing_region_codes_and_loinc_only(gold):
    codes = set(
        re.findall(r"region_code: (\S+)", (TERM / "region-tree.v1.yaml").read_text("utf-8"))
    )
    with (TERM / "loinc-labs.v1.csv").open(encoding="utf-8") as fh:
        loinc = {row["loinc_num"] for row in csv.DictReader(fh)}
    text = json.dumps(gold)
    for code in set(re.findall(r'"region_code": "([^"]+)"', text)):
        assert code in codes
    for hint in set(re.findall(r'"loinc_hint": "([^"]+)"', text)):
        assert hint in loinc


def test_no_icd10_prognosis_or_real_identity(built):
    for name in ("gold.jsonl", "docs.jsonl"):
        assert not FORBIDDEN.search(built[name]), name
    for line in built["docs.jsonl"].splitlines():
        d = json.loads(line)
        assert 1900 <= d["patient"]["birth_year"] <= 1950 and "SYNTHETIC" in d["text_clean"]


def test_deterministic_and_committed_up_to_date(built):
    assert golden_v3.build_all() == built
    assert golden_v3.build_all(seed=1)["gold.jsonl"] != built["gold.jsonl"]
    for name, text in built.items():
        assert (COMMITTED / name).read_text(encoding="utf-8") == text, name
