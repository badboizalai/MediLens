"""FHIR R4 Bundle -> extraction result, deterministic, no LLM (BR-045).

The Bundle is untrusted JSON: size, entry count and nesting are capped before mapping, and the
minimal R4 structure we read is checked with jsonschema. Patient and any resource type other than
Condition / Observation / Procedure are ignored, so identity fields never reach the result.
"""

from __future__ import annotations

import json

import structlog
from jsonschema import Draft202012Validator

from medilens_worker.extraction.service import ExtractionRun, map_regions
from medilens_worker.pipeline.state import NonRetryable

MAX_BYTES = 5 * 1024 * 1024
MAX_ENTRIES = 1000
MAX_DEPTH = 32  # arrays + objects; real R4 clinical resources stay well under this
MODEL = "fhir-r4-import"  # no model: recorded so the run says where the data came from
MAPPER_VERSION = "fhir-r4-1"  # stored as prompt_version; bump when the mapping changes
# shortcut: cardiology.v1 is the only Unit schema with diagnoses/observations/procedures lists;
# switch to a Unit-neutral schema once ml/schemas has one.
UNIT = "cardiology"
ICD10 = "http://hl7.org/fhir/sid/icd-10"
LOINC = "http://loinc.org"
UCUM = "http://unitsofmeasure.org"
# ICD-10 code prefix -> Unit (review condition (a) of PR #206). Only `UNIT` has a
# deterministic mapping; any other or mixed or uncoded outcome goes to the extraction fallback.
_ICD_UNITS = (
    (("I",), "cardiology"),
    (tuple(f"K0{i}" for i in range(9)), "dental"),  # K00-K08 teeth and supporting structures
    (("C", "D0", "D1", "D2", "D3", "D4"), "oncology"),  # C00-D49 neoplasms
)
QUOTE_MAX = 300  # common.v1.json Source.quote maxLength

log = structlog.get_logger()

_STR = {"type": "string"}
_CC = {
    "type": "object",
    "properties": {
        "text": _STR,
        "coding": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"system": _STR, "code": _STR, "display": _STR},
            },
        },
    },
}
_QTY = {
    "type": "object",
    "properties": {"value": {"type": "number"}, "unit": _STR, "system": _STR, "code": _STR},
}
_SITES = {"type": "array", "items": _CC}
_BUNDLE = Draft202012Validator(
    {
        "type": "object",
        "required": ["resourceType", "type"],
        "properties": {
            "resourceType": {"const": "Bundle"},
            "type": {"enum": ["collection", "document", "searchset"]},
            "entry": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "resource": {
                            "type": "object",
                            "required": ["resourceType"],
                            "properties": {"resourceType": _STR},
                        }
                    },
                },
            },
        },
    }
)
_RESOURCES = {
    "Condition": Draft202012Validator(
        {"type": "object", "properties": {"code": _CC, "bodySite": _SITES}}
    ),
    "Observation": Draft202012Validator(
        {
            "type": "object",
            "required": ["code"],
            "properties": {
                "code": _CC,
                "valueQuantity": _QTY,
                "valueString": _STR,
                "referenceRange": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {"low": _QTY, "high": _QTY, "text": _STR},
                    },
                },
            },
        }
    ),
    "Procedure": Draft202012Validator(
        {"type": "object", "properties": {"code": _CC, "bodySite": _SITES}}
    ),
}


class FhirRejected(NonRetryable):
    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


def _no_constant(name: str) -> None:
    raise ValueError(f"non-standard JSON constant {name}")


def _too_deep(root: object) -> bool:
    stack = [(root, 1)]
    while stack:
        node, depth = stack.pop()
        if depth > MAX_DEPTH:
            return True
        children = (
            node.values() if isinstance(node, dict) else node if isinstance(node, list) else ()
        )
        stack.extend((c, depth + 1) for c in children if isinstance(c, (dict, list)))
    return False


def _parse(data: bytes) -> dict:
    if len(data) > MAX_BYTES:
        raise FhirRejected("fhir_too_large")
    try:
        bundle = json.loads(data.decode("utf-8"), parse_constant=_no_constant)
    except RecursionError:
        raise FhirRejected("fhir_too_deep") from None
    except ValueError:  # includes UnicodeDecodeError and JSONDecodeError
        raise FhirRejected("fhir_invalid_json") from None
    if _too_deep(bundle):
        raise FhirRejected("fhir_too_deep")
    # error messages echo record content: keep them out of the reason (no PHI in logs)
    if not _BUNDLE.is_valid(bundle):
        raise FhirRejected("fhir_invalid_structure")
    if len(bundle.get("entry", [])) > MAX_ENTRIES:
        raise FhirRejected("fhir_too_many_entries")
    for e in bundle.get("entry", []):
        res = e.get("resource")
        if (
            res
            and res["resourceType"] in _RESOURCES
            and not _RESOURCES[res["resourceType"]].is_valid(res)
        ):
            raise FhirRejected("fhir_invalid_structure")
    return bundle


def _field(value: str | None) -> dict:
    """StringField from the digital record: exact, so confidence 1 (0 when absent); page 1."""
    return {
        "value": value,
        "confidence": 1.0 if value is not None else 0.0,
        "source": {"page": 1, "quote": (value or "")[:QUOTE_MAX]},
    }


def _text(cc: dict | None) -> str | None:
    if not cc:
        return None
    if cc.get("text"):
        return cc["text"]
    return next(
        (
            c.get("display") or c["code"]
            for c in cc.get("coding", [])
            if c.get("display") or c.get("code")
        ),
        None,
    )


def _codes(cc: dict | None, system: str) -> list[str]:
    return [
        c["code"]
        for c in (cc or {}).get("coding", [])
        if c.get("system") == system and c.get("code")
    ]


def _site(res: dict) -> str | None:
    # several sites are joined; map_region then sees several regions and abstains (never picks one)
    texts = [t for t in map(_text, res.get("bodySite", [])) if t]
    return ", ".join(texts) or None


def _diagnosis(res: dict) -> dict:
    d = {
        "text": _field(_text(res.get("code"))),
        "icd10_candidates": [{"code": c, "score": 1.0} for c in _codes(res.get("code"), ICD10)],
    }
    if site := _site(res):
        d["site"] = _field(site)
    return d


def _range(rr: dict) -> str | None:
    if rr.get("text"):
        return rr["text"]
    low, high = rr.get("low", {}), rr.get("high", {})
    lo, hi = low.get("value"), high.get("value")
    if lo is not None and hi is not None:
        s = f"{lo}-{hi}"
    elif lo is not None:
        s = f">={lo}"
    elif hi is not None:
        s = f"<={hi}"
    else:
        return None
    unit = low.get("unit") or high.get("unit")
    return f"{s} {unit}" if unit else s


def _observation(res: dict) -> dict:
    q = res.get("valueQuantity", {})
    value = q.get("value")
    unit = q.get("code") if q.get("system") == UCUM and q.get("code") else q.get("unit")
    if value is not None:
        quote = f"{value} {unit}" if unit else str(value)
    else:
        quote = (
            res.get("valueString") or ""
        )  # non-numeric result: shown to the reviewer, not coerced
    o = {
        "name": _field(_text(res["code"])),
        "value": {
            "value": value,
            "unit": unit,
            "confidence": 1.0 if value is not None else 0.0,
            "source": {"page": 1, "quote": quote[:QUOTE_MAX]},
        },
        "loinc_hint": next(iter(_codes(res["code"], LOINC)), None),
    }
    ranges = res.get("referenceRange", [])
    if ranges and (r := _range(ranges[0])):
        o["reference_range"] = _field(r)
    return o


def map_fhir_bundle(data: bytes, document_id: str) -> ExtractionRun:
    """Map a FHIR R4 Bundle to an ExtractionRun. Raises FhirRejected on invalid input."""
    bundle = _parse(data)
    resources = [e["resource"] for e in bundle.get("entry", []) if "resource" in e]
    by_type = {t: [r for r in resources if r["resourceType"] == t] for t in _RESOURCES}
    result = {
        "encounter": {},
        "diagnoses": [_diagnosis(r) for r in by_type["Condition"]],
        "observations": [_observation(r) for r in by_type["Observation"]],
        "procedures": [_field(_text(r.get("code"))) for r in by_type["Procedure"]],
    }
    flags = map_regions(result, UNIT)
    log.info(  # counts only, never resource content
        "fhir_import",
        conditions=len(by_type["Condition"]),
        observations=len(by_type["Observation"]),
        procedures=len(by_type["Procedure"]),
        ignored=len(resources) - sum(map(len, by_type.values())),
    )
    has_data = any(result[k] for k in ("diagnoses", "observations", "procedures"))
    return ExtractionRun(
        document_id,
        UNIT,
        MODEL,
        MAPPER_VERSION,
        0.0,
        1.0 if has_data else 0.0,
        result,
        flags,
    )


def route_unit(result: dict) -> str | None:
    """The one Unit all recognised ICD-10 codes agree on, else None (never a guess)."""
    units = {
        unit
        for d in result["diagnoses"]
        for c in d["icd10_candidates"]
        for prefixes, unit in _ICD_UNITS
        if c["code"].upper().startswith(prefixes)
    }
    return units.pop() if len(units) == 1 else None


def fhir_pages(result: dict) -> list[str]:
    """Plain text of the mapped clinical fields (no identity) for the extraction fallback."""
    lines = [d["text"]["value"] for d in result["diagnoses"]]
    lines += [d["site"]["value"] for d in result["diagnoses"] if "site" in d]
    lines += [
        f"{o['name']['value']}: {o['value']['source']['quote']}"
        + (f" ({o['reference_range']['value']})" if "reference_range" in o else "")
        for o in result["observations"]
    ]
    lines += [p["value"] for p in result["procedures"]]
    return ["\n".join(x for x in lines if x)]
