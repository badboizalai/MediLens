"""FHIR R4 export, no database (S25-T241). Synthetic data only.

The golden bundle is also the contract example validated by `tools/check_contracts.py` against
docs/architecture/contracts/fhir-r4-export-bundle.schema.json, so this test plus that check
validate what the builder produces. Regenerate: FHIR_GOLDEN_WRITE=1 pytest this file.
"""

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID

import pytest
from medilens.modules.clinical.application.fhir_export import (
    ExportCondition,
    ExportPatient,
    FhirExportService,
    build_bundle,
)
from medilens.modules.clinical.domain.models import ObservationView, ProfileNotFound

GOLDEN = (
    Path(__file__).resolve().parents[4]
    / "docs/architecture/contracts/examples/fhir-r4-export-bundle.valid.json"
)
NS = UUID("00000000-0000-4000-8000-000000000000")
PROFILE = UUID("0190a000-0000-7000-8000-000000000001")
AT = datetime(2026, 3, 1, tzinfo=timezone.utc)
CONDITIONS = [
    ExportCondition(
        UUID("0190a000-0000-7000-8000-000000000010"),
        "synthetic carcinoma",
        None,
        None,
        "II",
        "record",
        AT,
        (("lung_left_upper", "left"),),
    ),
    ExportCondition(
        UUID("0190a000-0000-7000-8000-000000000011"),
        "metastasis: bone",
        "suspected",
        None,
        None,
        "record",
        AT,
    ),
    ExportCondition(
        UUID("0190a000-0000-7000-8000-000000000012"),
        "dau o than ben phai",
        None,
        None,
        None,
        "patient_reported",
        AT,
        (("kidney_r", "right"),),
    ),
]
OBSERVATIONS = [
    ObservationView(
        UUID("0190a000-0000-7000-8000-000000000020"),
        "LVEF",
        "55",
        "%",
        "10230-1",
        50.0,
        70.0,
        AT,
        None,
    ),
    ObservationView(
        UUID("0190a000-0000-7000-8000-000000000021"),
        "Rhythm",
        "sinus",
        None,
        None,
        None,
        None,
        None,
        None,
    ),
]


def bundle() -> dict:
    return build_bundle(PROFILE, ExportPatient(1970, "female"), CONDITIONS, OBSERVATIONS, NS)


def test_bundle_matches_golden_contract_example() -> None:
    got = bundle()
    if os.environ.get("FHIR_GOLDEN_WRITE"):
        GOLDEN.write_text(json.dumps(got, indent=2, ensure_ascii=False) + "\n")
    assert got == json.loads(GOLDEN.read_text())


def test_patient_is_minimal_and_internal_ids_never_leave() -> None:
    b = bundle()
    assert b["resourceType"] == "Bundle" and b["type"] == "collection"
    patient = b["entry"][0]["resource"]
    assert set(patient) == {"resourceType", "id", "gender", "birthDate"}
    assert patient["birthDate"] == "1970"
    text = json.dumps(b)
    for internal in [PROFILE, *(c.id for c in CONDITIONS), *(o.id for o in OBSERVATIONS)]:
        assert str(internal) not in text
    refs = {e["resource"].get("subject", {}).get("reference") for e in b["entry"][1:]}
    assert refs == {b["entry"][0]["fullUrl"]}


def test_every_clinical_resource_is_tagged_with_its_source() -> None:
    tags = [e["resource"]["meta"]["tag"][0]["code"] for e in bundle()["entry"][1:]]
    assert tags == ["record", "record", "patient_reported", "record", "record"]


def test_suspected_is_provisional_and_no_icd_codes() -> None:
    conds = [
        e["resource"] for e in bundle()["entry"] if e["resource"]["resourceType"] == "Condition"
    ]
    assert conds[1]["verificationStatus"]["coding"][0]["code"] == "provisional"
    assert "verificationStatus" not in conds[0]
    assert all("coding" not in c["code"] for c in conds)  # LIC-002


def test_unknown_sex_and_missing_year_are_omitted() -> None:
    p = build_bundle(PROFILE, ExportPatient(None, "x"), [], [], NS)["entry"][0]["resource"]
    assert set(p) == {"resourceType", "id"}


def test_non_finite_value_stays_text() -> None:
    o = ObservationView(UUID(int=3), "x", "nan", None, None, None, None, None, None)
    r = build_bundle(PROFILE, ExportPatient(None, None), [], [o], NS)["entry"][1]["resource"]
    assert r["valueString"] == "nan" and "valueQuantity" not in r


def test_exports_are_not_linkable() -> None:
    a = build_bundle(PROFILE, ExportPatient(None, None), [], [], NS)
    b = build_bundle(PROFILE, ExportPatient(None, None), [], [], UUID(int=1))
    assert a["entry"][0]["fullUrl"] != b["entry"][0]["fullUrl"]


class FakeRepo:
    def __init__(self, owner: bool) -> None:
        self.owner = owner
        self.audits: list[tuple[UUID, str, UUID]] = []

    def resolve(self, subject: str) -> UUID | None:
        return None if subject == "stranger" else UUID(int=7)

    def owns(self, user_id: UUID, profile_id: UUID) -> bool:
        return self.owner

    def patient(self, profile_id: UUID) -> ExportPatient:
        return ExportPatient(1970, "female")

    def conditions(self, profile_id: UUID) -> list[ExportCondition]:
        return CONDITIONS

    def observations(self, profile_id: UUID, limit: int) -> list[ObservationView]:
        return OBSERVATIONS

    def audit(self, actor_id: UUID, action: str, profile_id: UUID) -> None:
        self.audits.append((actor_id, action, profile_id))


def test_owner_export_is_audited() -> None:
    repo = FakeRepo(owner=True)
    assert len(FhirExportService(repo).export("alice", PROFILE)["entry"]) == 6
    assert repo.audits == [(UUID(int=7), "clinical.fhir_export", PROFILE)]


@pytest.mark.parametrize(("subject", "owner"), [("bob", False), ("stranger", True)])
def test_non_owner_is_not_found_and_not_audited(subject: str, owner: bool) -> None:
    repo = FakeRepo(owner=owner)
    with pytest.raises(ProfileNotFound):
        FhirExportService(repo).export(subject, PROFILE)
    assert repo.audits == []
