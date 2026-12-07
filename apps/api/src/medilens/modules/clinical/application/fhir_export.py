"""FHIR R4 export (S25-T241): a profile's confirmed clinical data as a Bundle of type collection.

Rules: only confirmed data (rows exist in clinical.* only after the user confirms a review or
reports a finding themselves); Patient carries birth year and sex only (no name, no identifiers);
internal ids never leave: each export maps them to fresh UUIDs; every clinical resource is tagged
with its source (record / image_derived / patient_reported); no ICD-10 codes (LIC-002) and no
SNOMED CT (not licensed): body sites use the MediLens region_code system.
Schema subset: docs/architecture/contracts/fhir-r4-export-bundle.schema.json.
"""

import math
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any, Protocol
from uuid import UUID, uuid4, uuid5

from medilens.modules.clinical.domain.models import ObservationView, ProfileNotFound

CS = "https://medilens.app/fhir/CodeSystem/"
SOURCE_SYSTEM = CS + "data-source"
REGION_SYSTEM = CS + "region-code"
LOINC = "http://loinc.org"
CATEGORY = "http://terminology.hl7.org/CodeSystem/condition-category"
VERIFICATION = "http://terminology.hl7.org/CodeSystem/condition-ver-status"
GENDERS = {"male", "female", "other", "unknown"}
# shortcut: one query, no paging; page the export when a profile nears this many observations.
EXPORT_MAX = 10_000


@dataclass(frozen=True)
class ExportCondition:
    id: UUID
    label: str | None
    status: str | None  # oncology stated_as: "confirmed" | "suspected" (as the record states)
    severity: str | None
    stage: str | None
    source: str
    recorded_at: datetime | None
    sites: tuple[tuple[str, str | None], ...] = ()  # (region_code, laterality)


@dataclass(frozen=True)
class ExportPatient:
    birth_year: int | None
    sex_at_birth: str | None


class FhirExportRepository(Protocol):
    def resolve(self, subject: str) -> UUID | None: ...
    def owns(self, user_id: UUID, profile_id: UUID) -> bool: ...
    def patient(self, profile_id: UUID) -> ExportPatient: ...
    def conditions(self, profile_id: UUID) -> list[ExportCondition]: ...
    def observations(self, profile_id: UUID, limit: int) -> list[ObservationView]: ...
    def audit(self, actor_id: UUID, action: str, profile_id: UUID) -> None: ...


def _tag(source: str) -> dict[str, Any]:
    return {"tag": [{"system": SOURCE_SYSTEM, "code": source}]}


def _num(v: str | None) -> float | None:
    try:
        n = float(v)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None
    return n if math.isfinite(n) else None  # "nan"/"inf" are text, not JSON numbers


def _day(v: datetime | date | None) -> str | None:
    return None if v is None else v.date().isoformat() if isinstance(v, datetime) else v.isoformat()


def _site(region: str, side: str | None) -> dict[str, Any]:
    return {
        "coding": [{"system": REGION_SYSTEM, "code": region}],
        "text": f"{region} ({side})" if side else region,
    }


def _condition(c: ExportCondition, rid: str, subject: dict[str, str]) -> dict[str, Any]:
    cat = "problem-list-item" if c.source == "patient_reported" else "encounter-diagnosis"
    r: dict[str, Any] = {
        "resourceType": "Condition",
        "id": rid,
        "meta": _tag(c.source),
        "category": [{"coding": [{"system": CATEGORY, "code": cat}]}],
        "code": {"text": c.label or "unspecified"},
        "subject": subject,
    }
    if c.status in ("confirmed", "suspected"):  # never upgrade a suspected finding to confirmed
        code = "confirmed" if c.status == "confirmed" else "provisional"
        r["verificationStatus"] = {"coding": [{"system": VERIFICATION, "code": code}]}
    if c.severity:
        r["severity"] = {"text": c.severity}
    if c.sites:
        r["bodySite"] = [_site(region, side) for region, side in c.sites]
    if c.stage:
        r["stage"] = [{"summary": {"text": c.stage}}]
    if day := _day(c.recorded_at):
        r["recordedDate"] = day
    return r


def _quantity(value: float, unit: str | None) -> dict[str, Any]:
    return {"value": value, "unit": unit} if unit else {"value": value}


def _observation(o: ObservationView, rid: str, subject: dict[str, str]) -> dict[str, Any]:
    code: dict[str, Any] = {"text": o.name}
    if o.loinc_code:
        code["coding"] = [{"system": LOINC, "code": o.loinc_code}]
    r: dict[str, Any] = {
        "resourceType": "Observation",
        "id": rid,
        "meta": _tag("record"),  # observations are only projected from confirmed records
        "status": "final",
        "code": code,
        "subject": subject,
    }
    if o.observed_at:
        r["effectiveDateTime"] = o.observed_at.isoformat()
    num = _num(o.value)
    if num is not None:
        r["valueQuantity"] = _quantity(num, o.unit)
    elif o.value:
        r["valueString"] = o.value
    rng = {
        k: _quantity(v, o.unit)
        for k, v in (("low", o.ref_low), ("high", o.ref_high))
        if v is not None
    }
    if rng:
        r["referenceRange"] = [rng]
    return r


def build_bundle(
    profile_id: UUID,
    patient: ExportPatient,
    conditions: list[ExportCondition],
    observations: list[ObservationView],
    namespace: UUID,
) -> dict[str, Any]:
    """Pure. `namespace` salts the id mapping: one per export, so exports are not linkable."""

    def rid(internal: UUID) -> str:
        return str(uuid5(namespace, str(internal)))

    pid = rid(profile_id)
    subject = {"reference": f"urn:uuid:{pid}"}
    pat: dict[str, Any] = {"resourceType": "Patient", "id": pid}
    if patient.sex_at_birth in GENDERS:
        pat["gender"] = patient.sex_at_birth
    if patient.birth_year:
        pat["birthDate"] = f"{patient.birth_year:04d}"  # year only (partial date is valid R4)
    resources = [pat]
    resources += [_condition(c, rid(c.id), subject) for c in conditions]
    resources += [_observation(o, rid(o.id), subject) for o in observations]
    return {
        "resourceType": "Bundle",
        "type": "collection",
        "entry": [{"fullUrl": f"urn:uuid:{r['id']}", "resource": r} for r in resources],
    }


class FhirExportService:
    """The caller commits the DB transaction (the audit event rides on it)."""

    def __init__(self, repo: FhirExportRepository) -> None:
        self._repo = repo

    def export(self, subject: str, profile_id: UUID) -> dict[str, Any]:
        user = self._repo.resolve(subject)
        if user is None or not self._repo.owns(user, profile_id):
            raise ProfileNotFound
        bundle = build_bundle(
            profile_id,
            self._repo.patient(profile_id),
            self._repo.conditions(profile_id),
            self._repo.observations(profile_id, EXPORT_MAX),
            uuid4(),
        )
        self._repo.audit(user, "clinical.fhir_export", profile_id)
        return bundle
