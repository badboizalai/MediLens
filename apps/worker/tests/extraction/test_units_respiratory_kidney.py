"""S19-T184: respiratory and kidney_urology extraction: prompt per Unit, schema validation."""

import json

import pytest
from medilens_worker.extraction.prompts import extract_prompt, load_schemas
from medilens_worker.extraction.service import Completion, ExtractionError, run_extraction

NEW = {"respiratory": "Khoa Ho hap", "kidney_urology": "Khoa Than Tiet nieu"}
PAGES = ["Benh nhan: Nguyen Van Test\nCreatinin: 1.1 mg/dL"]


class Fake:
    def __init__(self, reply):
        self.reply = reply

    def complete(self, prompt, *, max_output_tokens=4096):
        return Completion(json.dumps(self.reply), "fake-model", 0.0)


def _field(value, quote="Creatinin: 1.1 mg/dL"):
    return {"value": value, "confidence": 0.9, "source": {"page": 1, "quote": quote}}


VALID = {
    "encounter": {},
    "diagnoses": [{"text": _field("Creatinin", "Creatinin"), "severity": None}],
    "observations": [{"name": _field("Creatinin", "Creatinin"), "value": _field(1.1)}],
    "procedures": [],
}


@pytest.mark.parametrize("unit", NEW)
def test_prompt_has_only_its_own_example(unit):
    p = extract_prompt(unit, load_schemas()[unit], PAGES)
    assert NEW[unit] in p and "Nguyen Van Test" in p
    assert all(m not in p for u, m in NEW.items() if u != unit)


@pytest.mark.parametrize("unit", NEW)
def test_valid_reply_passes_schema(unit):
    run = run_extraction("d1", PAGES, Fake(VALID), unit=unit)
    assert run.unit == unit and run.result["observations"][0]["value"]["value"] == 1.1


@pytest.mark.parametrize("unit", NEW)
def test_invalid_reply_is_rejected_after_repair(unit):
    bad = {"encounter": {}, "diagnoses": "not a list"}
    with pytest.raises(ExtractionError, match="schema validation"):
        run_extraction("d1", PAGES, Fake(bad), unit=unit)
