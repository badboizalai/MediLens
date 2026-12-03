import json
import urllib.request
import uuid
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator
from medilens_worker.extraction.prompts import load_schemas
from medilens_worker.extraction.service import HttpGatewayClient
from medilens_worker.importers import fhir
from medilens_worker.importers.fhir import FhirRejected, map_fhir_bundle
from medilens_worker.pipeline.state import NonRetryable
from medilens_worker.storage.results import to_object
from referencing import Registry, Resource

FIXTURES = Path(__file__).parent / "fixtures" / "fhir"
CONTRACTS = Path(__file__).resolve().parents[3] / "docs/architecture/contracts"
DOC = str(uuid.uuid4())


def sf(v, conf=1.0):
    return {"value": v, "confidence": conf, "source": {"page": 1, "quote": v or ""}}


def load(name: str) -> bytes:
    return (FIXTURES / name).read_bytes()


def result_validator() -> Draft202012Validator:
    schemas = load_schemas()
    reg = Registry().with_resources(
        [(s["$id"], Resource.from_contents(s)) for s in schemas.values()]
    )
    return Draft202012Validator(schemas["cardiology"], registry=reg)


@pytest.fixture(autouse=True)
def no_llm(monkeypatch):
    """BR-045: a FHIR import must never reach the AI Gateway (or any network)."""

    def boom(*a, **k):
        raise AssertionError("LLM/network called during FHIR import")

    monkeypatch.setattr(HttpGatewayClient, "complete", boom)
    monkeypatch.setattr(urllib.request, "urlopen", boom)


def test_cardiology_collection_maps_every_field():
    run = map_fhir_bundle(load("cardiology-collection.json"), DOC)
    r = run.result

    assert r["encounter"] == {}
    assert r["diagnoses"][0] == {
        "text": sf("Essential (primary) hypertension"),
        "icd10_candidates": [{"code": "I10", "score": 1.0}],
        "region": {"region_code": None, "confidence": 0.0},
    }
    assert r["diagnoses"][1] == {
        "text": sf("Anterior wall myocardial infarction"),
        "icd10_candidates": [{"code": "I21.0", "score": 1.0}],
        "site": sf("Left ventricle"),
        "region": {"region_code": "heart_lv", "confidence": 0.9},
    }
    assert len(r["diagnoses"]) == 2
    assert r["observations"] == [
        {
            "name": sf("Creatinine [Mass/volume] in Serum or Plasma"),
            "value": {
                "value": 1.2,
                "unit": "mg/dL",
                "confidence": 1.0,
                "source": {"page": 1, "quote": "1.2 mg/dL"},
            },
            "reference_range": sf("0.7-1.3 mg/dL"),
            "loinc_hint": "2160-0",
        }
    ]
    assert r["procedures"] == [sf("Coronary angioplasty")]
    assert run.flags == [{"path": "$.diagnoses[0].region", "reason": "region_unmapped"}]
    assert (run.unit, run.model, run.cost_usd, run.repaired) == (
        "cardiology",
        fhir.MODEL,
        0.0,
        False,
    )
    assert run.confidence == 1.0
    result_validator().validate(r)
    contract = json.loads((CONTRACTS / "extraction-result.schema.json").read_text())
    Draft202012Validator(contract).validate(to_object(run))


def test_patient_identity_never_copied():
    run = map_fhir_bundle(load("cardiology-collection.json"), DOC)
    dumped = json.dumps(to_object(run))
    for s in ("Nguyen Van Test", "SYNTHETIC-0000", "1900-01-01", "Patient/p1"):
        assert s not in dumped


def test_unknown_codes_kept_with_region_unmapped():
    run = map_fhir_bundle(load("unmapped-searchset.json"), DOC)
    r = run.result

    assert r["diagnoses"] == [
        {
            "text": sf("Synthetic gallbladder finding"),
            "icd10_candidates": [],  # SNOMED only: never converted to ICD-10
            "site": sf("gallbladder"),
            "region": {"region_code": None, "confidence": 0.0},
        }
    ]
    assert r["observations"] == [
        {
            "name": sf("Synthetic local test"),
            "value": {
                "value": None,
                "unit": None,
                "confidence": 0.0,
                "source": {"page": 1, "quote": "positive"},
            },
            "reference_range": sf("negative (as printed)"),
            "loinc_hint": None,
        }
    ]
    assert r["procedures"] == []
    assert run.flags == [{"path": "$.diagnoses[0].region", "reason": "region_unmapped"}]
    result_validator().validate(r)


def _bundle(entries, type_="collection") -> bytes:
    return json.dumps({"resourceType": "Bundle", "type": type_, "entry": entries}).encode()


def test_unitless_value_and_open_range():
    obs = {
        "resourceType": "Observation",
        "code": {"text": "Synthetic score"},
        "valueQuantity": {"value": 5},
        "referenceRange": [{"high": {"value": 10}}],
    }
    o = map_fhir_bundle(_bundle([{"resource": obs}]), DOC).result["observations"][0]
    assert o["value"]["source"]["quote"] == "5"
    assert o["reference_range"] == sf("<=10")


@pytest.mark.parametrize(
    ("data", "reason"),
    [
        (load("invalid-resource.json"), "fhir_invalid_structure"),
        (_bundle([], "transaction"), "fhir_invalid_structure"),
        (b'{"resourceType": "Patient"}', "fhir_invalid_structure"),
        (b"[]", "fhir_invalid_structure"),
        (b"{not json", "fhir_invalid_json"),
        (b"\xff\xfe", "fhir_invalid_json"),
        (b'{"resourceType": "Bundle", "type": "collection", "x": NaN}', "fhir_invalid_json"),
        (b"[" * 100_000 + b"]" * 100_000, "fhir_too_deep"),
        (
            _bundle(
                [{"resource": {"resourceType": "Basic", "x": json.loads("[" * 40 + "]" * 40)}}]
            ),
            "fhir_too_deep",
        ),
        (b" " * (fhir.MAX_BYTES + 1), "fhir_too_large"),
        (_bundle([{}] * (fhir.MAX_ENTRIES + 1)), "fhir_too_many_entries"),
    ],
    ids=[
        "bad-resource",
        "bundle-type",
        "not-bundle",
        "not-object",
        "bad-json",
        "bad-utf8",
        "nan",
        "deep-recursion",
        "deep-nesting",
        "oversize",
        "too-many-entries",
    ],
)
def test_rejects(data, reason):
    with pytest.raises(FhirRejected) as e:
        map_fhir_bundle(data, DOC)
    assert e.value.reason == reason
    assert isinstance(e.value, NonRetryable)
