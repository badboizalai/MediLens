"""S23-T224: CT report findings on the personal mesh as image_derived (BR-042, BR-044).

No database: pure domain, the service with a fake repository, and the route with that service.
Synthetic data only.
"""

from typing import Any
from uuid import UUID, uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from medilens.core.config import get_settings
from medilens.core.errors import AppError, app_error_handler
from medilens.modules.clinical.api import router as cl_router
from medilens.modules.clinical.application.service import ClinicalService
from medilens.modules.clinical.domain.models import (
    CT_DISCLAIMER_KEY,
    ProfileNotFound,
    link_ct_findings,
)
from medilens.shared.auth import Principal, get_current_user

from .conftest import leaf

ALICE, BOB = "alice", "bob"
ALICE_USER, BOB_USER = uuid4(), uuid4()
PROFILE, REPORT, SERIES = uuid4(), uuid4(), uuid4()


def ct(*findings: dict[str, Any]) -> dict[str, Any]:
    return {"findings": list(findings)}


def item(
    code: str | None, side: str | None = None, assertion: str = "present", text: str = "x"
) -> dict[str, Any]:
    return {
        "text": leaf(text),
        "laterality": side,
        "region": {"region_code": code, "confidence": 0.9},
        "assertion": assertion,
        "measurement_text": None,
        "provenance": "report",
    }


def test_present_finding_links_to_mesh_only_when_region_is_meshed() -> None:
    raw = ct(item("kidney_l", "left", text="synthetic cyst"), item("liver"))
    views, resected = link_ct_findings([(REPORT, raw, {})], frozenset({"kidney_l"}))
    got = {v.region_code: v for v in views}
    assert got["kidney_l"].mesh_ref == "kidney_l"
    assert got["liver"].mesh_ref is None  # not in the manifest: template region, nothing made up
    assert got["kidney_l"].laterality == "left" and got["kidney_l"].label == "synthetic cyst"
    assert {v.source for v in views} == {"image_derived"}
    assert {v.document_id for v in views} == {REPORT}
    assert resected == []


def test_absent_is_not_drawn_and_resected_marks_the_organ() -> None:
    raw = ct(item("spleen", assertion="absent"), item("kidney_r", "right", "resected"))
    views, resected = link_ct_findings([(REPORT, raw, {})], frozenset({"spleen", "kidney_r"}))
    assert views == []
    assert resected == ["kidney_r"]


def test_resected_organ_is_never_drawn_from_the_mesh() -> None:
    # CS-017: the record wins over segmentation that still shows the organ
    raw = ct(item("kidney_r", "right", "resected"), item("kidney_r", "right", text="clips"))
    views, resected = link_ct_findings([(REPORT, raw, {})], frozenset({"kidney_r"}))
    assert [v.mesh_ref for v in views] == [None] and resected == ["kidney_r"]


def test_no_region_or_bad_region_is_never_located() -> None:
    raw = ct(item(None), item("Bad Code"), {**item("liver"), "provenance": "model"})
    views, _ = link_ct_findings([(REPORT, raw, {})], frozenset({"liver"}))
    assert views == []  # BR-042: location only from report text that names a region


def test_user_edit_wins_on_the_label() -> None:
    raw = ct(item("liver", text="model text"))
    views, _ = link_ct_findings([(REPORT, raw, {"findings[0].text": "user text"})], frozenset())
    assert views[0].label == "user text"


def test_non_ct_runs_are_ignored() -> None:
    views, resected = link_ct_findings([(REPORT, {"teeth": []}, {})], frozenset())
    assert views == [] and resected == []


class FakeRepo:
    def __init__(self) -> None:
        self.reports = [(REPORT, ct(item("kidney_l", "left")), {})]
        self.calls: list[tuple[str, Any]] = []

    def resolve(self, subject: str) -> UUID | None:
        return {ALICE: ALICE_USER, BOB: BOB_USER}.get(subject)

    def owns(self, user_id: UUID, profile_id: UUID) -> bool:
        return user_id == ALICE_USER and profile_id == PROFILE

    def ct_reports(self, profile_id: UUID, report_id: UUID | None) -> list[Any]:
        self.calls.append(("ct_reports", report_id))
        return self.reports

    def mesh_regions(self, profile_id: UUID, series_id: UUID) -> frozenset[str]:
        self.calls.append(("mesh_regions", series_id))
        return frozenset({"kidney_l"})


def test_service_owner_gets_mesh_refs_from_the_given_series() -> None:
    repo = FakeRepo()
    views, _ = ClinicalService(repo).ct_findings(ALICE, PROFILE, REPORT, SERIES)  # type: ignore[arg-type]
    assert views[0].mesh_ref == "kidney_l"
    assert repo.calls == [("ct_reports", REPORT), ("mesh_regions", SERIES)]


def test_service_without_series_falls_back_to_template() -> None:
    repo = FakeRepo()
    views, _ = ClinicalService(repo).ct_findings(ALICE, PROFILE, None, None)  # type: ignore[arg-type]
    assert views[0].mesh_ref is None and ("mesh_regions", None) not in repo.calls


@pytest.mark.parametrize("subject", [BOB, "stranger"])
def test_service_denies_other_users_without_reading(subject: str) -> None:
    repo = FakeRepo()
    with pytest.raises(ProfileNotFound):
        ClinicalService(repo).ct_findings(subject, PROFILE, None, SERIES)  # type: ignore[arg-type]
    assert repo.calls == []


@pytest.fixture
def client() -> TestClient:
    app = FastAPI()
    app.add_exception_handler(AppError, app_error_handler)
    app.include_router(cl_router.router, prefix="/v1")
    who = {"sub": ALICE}
    app.dependency_overrides[cl_router.get_service] = lambda: ClinicalService(FakeRepo())  # type: ignore[arg-type]
    app.dependency_overrides[get_current_user] = lambda: Principal(sub=who["sub"])
    c = TestClient(app)
    c.who = who  # type: ignore[attr-defined]
    return c


URL = f"/v1/profiles/{PROFILE}/ct-findings"


def test_route_is_404_while_ct_flag_is_off(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(get_settings(), "ct_enabled", False)
    assert client.get(URL).status_code == 404


def test_route_owner_vs_other(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(get_settings(), "ct_enabled", True)
    r = client.get(f"{URL}?series_id={SERIES}")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["disclaimer_key"] == CT_DISCLAIMER_KEY
    assert body["findings"] == [
        {
            "region_code": "kidney_l",
            "laterality": "left",
            "label": "x",
            "document_id": str(REPORT),
            "source": "image_derived",
            "mesh_ref": "kidney_l",
        }
    ]
    assert body["resected_regions"] == []
    client.who["sub"] = BOB  # type: ignore[attr-defined]
    denied = client.get(URL)
    assert denied.status_code == 404
    assert denied.headers["content-type"].startswith("application/problem+json")
