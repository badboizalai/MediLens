import re
from collections.abc import Callable, Iterator, Sequence
from datetime import datetime
from functools import lru_cache
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Path, Response
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy.orm import Session, sessionmaker

from medilens.core.config import get_settings
from medilens.core.db import make_engine, make_session_factory
from medilens.modules.identity.api.dependencies import get_revocation_store
from medilens.modules.identity.application.consent_service import ConsentService
from medilens.modules.identity.application.dsr_service import DsrService
from medilens.modules.identity.application.session_service import RevocationStore, SessionService
from medilens.modules.identity.domain.consent import ConsentType
from medilens.modules.identity.domain.dsr import CONFIRM_PHRASE, PhiKeyShredder, ProfileStore
from medilens.modules.identity.infra.cognito_revoker import CognitoRevoker
from medilens.modules.identity.infra.dsr_repository import SqlDsrRepository
from medilens.modules.identity.infra.phi_key_shredder import make_phi_key_shredder
from medilens.modules.identity.infra.settings import PhiServiceSettings, get_identity_settings
from medilens.shared.auth import Principal, get_current_user

router = APIRouter(tags=["identity"])

_PROBLEMS = {
    400: {"description": "Validation failed"},
    401: {"description": "Unauthenticated"},
    404: {"description": "Not found"},
}


class MeOut(BaseModel):
    sub: str
    roles: list[str]


@router.get("/me", response_model=MeOut)
def me(user: Annotated[Principal, Depends(get_current_user)]) -> MeOut:
    return MeOut(sub=user.sub, roles=sorted(user.roles))


@lru_cache
def get_session_factory() -> sessionmaker[Session]:
    return make_session_factory(make_engine())


def get_session(
    factory: Annotated[sessionmaker[Session], Depends(get_session_factory)],
) -> Iterator[Session]:
    with factory() as session:  # uncommitted work is rolled back on close
        yield session


def get_dsr_stores() -> Sequence[ProfileStore]:
    """Wired in main.py (identity must not import the other modules)."""
    raise RuntimeError("DSR stores are not wired")


def get_subject_erasers() -> Sequence[Callable[[str], None]]:
    """Wired in main.py: stores keyed by the IdP subject, not by profile."""
    return ()


@lru_cache  # a RuntimeError (missing config outside local) is not cached: every erase fails
def get_phi_key_shredder() -> PhiKeyShredder:
    s = PhiServiceSettings()
    return make_phi_key_shredder(get_settings().env, s.url, s.secret)


def get_dsr_service(
    session: Annotated[Session, Depends(get_session)],
    stores: Annotated[Sequence[ProfileStore], Depends(get_dsr_stores)],
    shredder: Annotated[PhiKeyShredder, Depends(get_phi_key_shredder)],
    subject_erasers: Annotated[Sequence[Callable[[str], None]], Depends(get_subject_erasers)],
) -> DsrService:
    return DsrService(SqlDsrRepository(session), stores, shredder, subject_erasers)


def get_consent_service(session: Annotated[Session, Depends(get_session)]) -> ConsentService:
    return ConsentService(SqlDsrRepository(session))


def get_session_service(
    session: Annotated[Session, Depends(get_session)],
    store: Annotated[RevocationStore, Depends(get_revocation_store)],
) -> SessionService:
    return SessionService(
        SqlDsrRepository(session), CognitoRevoker(get_identity_settings().user_pool_id), store
    )


Service = Annotated[DsrService, Depends(get_dsr_service)]
Consents = Annotated[ConsentService, Depends(get_consent_service)]
User = Annotated[Principal, Depends(get_current_user)]


class WithdrawOut(BaseModel):
    type: str
    withdrawn_at: datetime


class GrantIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    terms_version: str = Field(min_length=1, max_length=64, examples=["consent-v0.1-draft"])


class ConsentOut(BaseModel):
    type: str
    terms_version: str
    given_at: datetime
    withdrawn_at: datetime | None


class EraseIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    confirmation: Annotated[str, Field(pattern=f"^{re.escape(CONFIRM_PHRASE)}$")]

    @field_validator("confirmation")
    @classmethod
    def _phrase(cls, v: str) -> str:
        if v != CONFIRM_PHRASE:
            raise ValueError(f"type exactly: {CONFIRM_PHRASE}")
        return v


class ReceiptOut(BaseModel):
    receipt_id: UUID


@router.get("/me/export", responses=_PROBLEMS)
def export_me(user: User, service: Service) -> dict[str, Any]:
    """JSON bundle of everything held about the caller; original-file URLs expire in 15 min."""
    return service.export(user.sub)


@router.get("/me/consents", response_model=list[ConsentOut], responses=_PROBLEMS)
def list_consents(user: User, consents: Consents) -> list[dict[str, Any]]:
    """Current state per type (newest record); full history is in GET /me/export."""
    return consents.current(user.sub)


@router.post("/me/consents/{consent_type}", response_model=ConsentOut, responses=_PROBLEMS)
def grant_consent(
    consent_type: ConsentType, body: GrantIn, user: User, consents: Consents
) -> dict[str, Any]:
    """Grants or re-grants; idempotent while the same terms_version is active."""
    return consents.grant(user.sub, consent_type, body.terms_version)


@router.post(
    "/me/consents/{consent_type}/withdraw", response_model=WithdrawOut, responses=_PROBLEMS
)
def withdraw_consent(
    consent_type: Annotated[str, Path(pattern=r"^[a-z][a-z0-9_]{0,63}$")],
    user: User,
    consents: Consents,
) -> WithdrawOut:
    return WithdrawOut(type=consent_type, withdrawn_at=consents.withdraw(user.sub, consent_type))


@router.delete("/me", response_model=ReceiptOut, responses=_PROBLEMS)
def erase_me(body: EraseIn, user: User, service: Service) -> ReceiptOut:
    """Irreversible. Idempotent: repeating returns the original receipt."""
    return ReceiptOut(receipt_id=service.erase(user.sub))


@router.post("/me/sessions/revoke", status_code=204, responses=_PROBLEMS)
def sign_out_all_devices(
    user: User, service: Annotated[SessionService, Depends(get_session_service)]
) -> Response:
    """SEC-ID-07: revoke every session of the caller (refresh tokens at the IdP; access tokens
    issued so far are rejected by this API). No parameters: only the caller's own sessions."""
    service.sign_out_all(user.sub)
    return Response(status_code=204)
