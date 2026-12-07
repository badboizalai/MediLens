from collections.abc import Iterator
from datetime import datetime
from functools import lru_cache
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy.orm import Session, sessionmaker

from medilens.core.db import make_engine, make_session_factory
from medilens.core.flags import flag_enabled
from medilens.modules.clinical.application.service import MAX_LIMIT, ClinicalService
from medilens.modules.clinical.domain.models import CT_DISCLAIMER_KEY, ProfileNotFound
from medilens.modules.clinical.infra.location_ner import locate
from medilens.modules.clinical.infra.sql_repository import SqlClinicalRepository
from medilens.shared.auth import Principal, get_current_user

router = APIRouter(tags=["clinical"])

_PROBLEMS = {
    400: {"description": "Validation failed"},
    401: {"description": "Unauthenticated"},
    404: {"description": "Not found"},
}


class FindingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    region_code: str
    laterality: str | None
    severity: str | None
    unit_code: str | None
    is_metastasis: bool
    observed_at: datetime | None
    document_id: UUID | None
    label: str | None
    source: str
    # BR-044: sources disagree. The UI shows a mismatch warning on every flagged finding.
    conflict: Literal["preferred", "superseded", "unresolved"] | None = None
    conflicts_with: list[UUID] = []


class ObservationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    name: str
    value: str | None
    unit: str | None
    loinc_code: str | None
    ref_low: float | None
    ref_high: float | None
    observed_at: datetime | None
    document_id: UUID | None


class FindingsPage(BaseModel):
    findings: list[FindingOut]
    observations: list[ObservationOut]  # first page only
    next_cursor: UUID | None


class ReportIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: Annotated[str, Field(min_length=1, max_length=500, pattern=r"\S")]
    observed_at: datetime | None = None

    @field_validator("observed_at", mode="before")
    @classmethod
    def _iso_string_only(cls, v: object) -> object:
        if v is not None and not isinstance(v, (str, datetime)):
            raise ValueError("expected an ISO 8601 date-time string")  # no epoch numbers (ST201)
        return v

    @field_validator("text")
    @classmethod
    def _not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("blank")
        return v.strip()


class ReportOut(BaseModel):
    emergency: bool
    message_key: str | None = None  # "emergency_115": show 115 before anything else (BR-041)
    label_key: str | None = None  # "you_described" (BR-040)
    condition_id: UUID | None = None
    region_code: str | None = None
    laterality: str | None = None


class CtFindingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    region_code: str
    laterality: str | None
    label: str | None
    document_id: UUID
    source: Literal["image_derived"]
    mesh_ref: str | None  # null: show on the template region, stated as a general model


class CtFindingsOut(BaseModel):
    disclaimer_key: Literal["ct_illustration_not_radiology_read"] = CT_DISCLAIMER_KEY
    findings: list[CtFindingOut]
    resected_regions: list[str]  # hide these organs, even if the CT mesh has them


def require_ct_enabled() -> None:
    if not flag_enabled("ct_enabled"):
        raise ProfileNotFound  # same body as any unknown resource: the feature is not revealed


@lru_cache
def get_session_factory() -> sessionmaker[Session]:
    return make_session_factory(make_engine())


def get_session(
    factory: Annotated[sessionmaker[Session], Depends(get_session_factory)],
) -> Iterator[Session]:
    with factory() as session:
        yield session


def get_service(session: Annotated[Session, Depends(get_session)]) -> ClinicalService:
    return ClinicalService(SqlClinicalRepository(session), locate)


@router.get("/profiles/{profile_id}/findings", response_model=FindingsPage, responses=_PROBLEMS)
def list_findings(
    profile_id: UUID,
    user: Annotated[Principal, Depends(get_current_user)],
    service: Annotated[ClinicalService, Depends(get_service)],
    cursor: UUID | None = None,
    limit: Annotated[int, Query(ge=1, le=MAX_LIMIT)] = 50,
) -> FindingsPage:
    findings, observations, nxt = service.list_findings(user.sub, profile_id, cursor, limit)
    return FindingsPage(
        findings=[FindingOut.model_validate(f) for f in findings],
        observations=[ObservationOut.model_validate(o) for o in observations],
        next_cursor=nxt,
    )


@router.post(
    "/profiles/{profile_id}/reported-findings",
    response_model=ReportOut,
    response_model_exclude_none=True,
    status_code=201,
    responses=_PROBLEMS,
)
def report_finding(
    profile_id: UUID,
    body: ReportIn,
    response: Response,
    user: Annotated[Principal, Depends(get_current_user)],
    service: Annotated[ClinicalService, Depends(get_service)],
    session: Annotated[Session, Depends(get_session)],
) -> ReportOut:
    r = service.report(user.sub, profile_id, body.text, body.observed_at)
    if r.emergency:
        response.status_code = 200  # nothing stored
        return ReportOut(emergency=True, message_key="emergency_115")
    session.commit()
    return ReportOut(
        emergency=False,
        label_key="you_described",
        condition_id=r.condition_id,
        region_code=r.region_code,
        laterality=r.laterality,
    )


@router.get(
    "/profiles/{profile_id}/ct-findings",
    response_model=CtFindingsOut,
    responses=_PROBLEMS,
    dependencies=[Depends(require_ct_enabled)],
)
def list_ct_findings(
    profile_id: UUID,
    user: Annotated[Principal, Depends(get_current_user)],
    service: Annotated[ClinicalService, Depends(get_service)],
    report_id: UUID | None = None,
    series_id: UUID | None = None,
) -> CtFindingsOut:
    """Confirmed CT radiology-report findings as illustrations (BR-042, BR-044 image_derived).
    `report_id` limits to one report; `series_id` is the CT series of the same study whose
    mesh the findings are placed on. Absent findings are not returned."""
    findings, resected = service.ct_findings(user.sub, profile_id, report_id, series_id)
    return CtFindingsOut(
        findings=[CtFindingOut.model_validate(f) for f in findings], resected_regions=resected
    )
