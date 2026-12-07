import logging
from collections.abc import Iterator
from functools import lru_cache
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from medilens.core.db import make_engine, make_session_factory
from medilens.modules.patient.application.service import PatientService
from medilens.modules.patient.domain.models import (
    DeviceKind,
    OrganStatus,
    Source,
    VariantCode,
)
from medilens.modules.patient.infra.regions import region_codes
from medilens.modules.patient.infra.sql_repository import SqlPatientRepository
from medilens.shared.auth import Principal, get_current_user

log = logging.getLogger(__name__)
router = APIRouter(tags=["patient"])

_PROBLEMS = {
    400: {"description": "Validation failed"},
    401: {"description": "Unauthenticated"},
    404: {"description": "Not found"},
}
MAX_ITEMS = 100
Year = Annotated[int, Field(ge=1900, le=2100)]


def _region_enum(schema: dict[str, Any]) -> None:
    schema["enum"] = sorted(region_codes())  # state the real constraint in OpenAPI (R11-06)


RegionCode = Annotated[str, Field(json_schema_extra=_region_enum)]


def _known_region(code: str) -> str:
    if code not in region_codes():
        raise ValueError("unknown_region_code")
    return code


class _Item(BaseModel):
    model_config = ConfigDict(extra="forbid", use_enum_values=True)
    source: Source


class OrganStatusItem(_Item):
    region_code: RegionCode
    status: OrganStatus
    since_year: Year | None = None
    _region = field_validator("region_code")(_known_region)


class DeviceItem(_Item):
    kind: DeviceKind
    region_code: RegionCode
    since_year: Year | None = None
    _region = field_validator("region_code")(_known_region)


class VariantItem(_Item):
    code: VariantCode
    note: Annotated[str, Field(max_length=200)] | None = None


class Anatomy(BaseModel):
    model_config = ConfigDict(extra="forbid")
    organ_status: Annotated[list[OrganStatusItem], Field(max_length=MAX_ITEMS)]
    devices: Annotated[list[DeviceItem], Field(max_length=MAX_ITEMS)]
    variants: Annotated[list[VariantItem], Field(max_length=MAX_ITEMS)]


@lru_cache
def get_session_factory() -> sessionmaker[Session]:
    return make_session_factory(make_engine())


def get_session(
    factory: Annotated[sessionmaker[Session], Depends(get_session_factory)],
) -> Iterator[Session]:
    with factory() as session:  # uncommitted work is rolled back on close
        yield session


def get_service(session: Annotated[Session, Depends(get_session)]) -> PatientService:
    return PatientService(SqlPatientRepository(session))


@router.get("/profiles/{profile_id}/anatomy", response_model=Anatomy, responses=_PROBLEMS)
def get_anatomy(
    profile_id: UUID,
    user: Annotated[Principal, Depends(get_current_user)],
    service: Annotated[PatientService, Depends(get_service)],
    session: Annotated[Session, Depends(get_session)],
) -> Anatomy:
    anatomy = service.get_anatomy(user.sub, profile_id)
    try:
        session.commit()  # persists the viewer.opened row; never fails the read
    except SQLAlchemyError:
        log.warning("viewer.opened commit failed")
    return Anatomy.model_validate(anatomy)


@router.put("/profiles/{profile_id}/anatomy", response_model=Anatomy, responses=_PROBLEMS)
def put_anatomy(
    profile_id: UUID,
    body: Anatomy,
    user: Annotated[Principal, Depends(get_current_user)],
    service: Annotated[PatientService, Depends(get_service)],
    session: Annotated[Session, Depends(get_session)],
) -> Anatomy:
    """Replaces all three lists."""
    stored = service.set_anatomy(user.sub, profile_id, body.model_dump(exclude_none=True))
    session.commit()
    return Anatomy.model_validate(stored)
