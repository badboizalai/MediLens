from collections.abc import AsyncIterator, Callable, Sequence
from contextlib import asynccontextmanager
from functools import lru_cache
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import Engine
from sqlalchemy.exc import DataError
from sqlalchemy.orm import Session
from starlette.exceptions import HTTPException as StarletteHTTPException

from medilens.core.config import Settings, get_settings
from medilens.core.db import assert_rls_enforced, make_engine
from medilens.core.errors import (
    AppError,
    app_error_handler,
    db_data_error_handler,
    document_validation_as_400,
    http_error_handler,
    unhandled_error_handler,
    validation_error_handler,
)
from medilens.core.logging import configure_logging
from medilens.core.middleware import RequestIdMiddleware, SecurityHeadersMiddleware
from medilens.modules.admin.api.router import router as admin_router
from medilens.modules.analytics.infra.dsr import SqlAnalyticsDsr
from medilens.modules.clinical.api.fhir_router import router as fhir_router
from medilens.modules.clinical.api.router import router as clinical_router
from medilens.modules.clinical.application.service import ClinicalService
from medilens.modules.clinical.infra.dsr import SqlClinicalDsr
from medilens.modules.clinical.infra.sql_repository import SqlClinicalRepository
from medilens.modules.document.api import router as document_api
from medilens.modules.document.api.router import router as document_router
from medilens.modules.document.application.rate_limit import UsageLimiter
from medilens.modules.document.domain.ports import DsrStorage
from medilens.modules.document.infra.dsr import SqlDocumentDsr
from medilens.modules.extraction.api import router as extraction_api
from medilens.modules.extraction.infra.dsr import SqlExtractionDsr
from medilens.modules.identity.api import router as identity_api
from medilens.modules.identity.api.dependencies import get_token_validator
from medilens.modules.identity.api.router import router as identity_router
from medilens.modules.identity.application.consent_service import ConsentService
from medilens.modules.identity.domain.dsr import ProfileStore
from medilens.modules.identity.infra.dsr_repository import SqlDsrRepository
from medilens.modules.knowledge.api.router import router as knowledge_router
from medilens.modules.knowledge.infra.dsr import SqlKnowledgeDsr
from medilens.modules.patient.api.router import router as patient_router
from medilens.modules.sharing.api.router import router as sharing_router
from medilens.modules.sharing.infra.dsr import SqlSharingDsr
from medilens.shared.auth import register_token_validator
from medilens.shared.client_flags import router as flags_router

API_PREFIX = "/v1"  # every module router mounts under this prefix


def clinical_confirm_hook(
    session: Annotated[Session, Depends(extraction_api.get_session)],
) -> Callable[[UUID], None]:
    """Confirming an extraction projects it into clinical findings, in the same transaction."""
    return ClinicalService(SqlClinicalRepository(session)).project_run


def dsr_stores(
    session: Annotated[Session, Depends(identity_api.get_session)],
    storage: Annotated[DsrStorage, Depends(document_api.get_dsr_storage)],
) -> Sequence[ProfileStore]:
    """Every store of personal data, one transaction. Erasure order: dependants first."""
    cfg = get_settings()
    return [
        SqlClinicalDsr(session),
        SqlExtractionDsr(session),
        SqlDocumentDsr(session, storage),
        SqlKnowledgeDsr(session),
        SqlSharingDsr(session),
        SqlAnalyticsDsr(
            analytics_engine(cfg.analytics_database_url or cfg.database_url), cfg.marts_pseudo_salt
        ),
    ]


@lru_cache
def analytics_engine(url: str) -> Engine:
    return make_engine(url or None)  # empty = DATABASE_URL


def subject_erasers(
    limiter: Annotated[UsageLimiter, Depends(document_api.get_limiter)],
) -> Sequence[Callable[[str], None]]:
    """Stores keyed by the IdP subject, not the profile (rate-limit counters)."""
    return [limiter.erase_subject]


def consent_gate(
    session: Annotated[Session, Depends(document_api.get_session)],
) -> ConsentService:
    """Document asks identity for consent through its service, in the upload's transaction."""
    return ConsentService(SqlDsrRepository(session))


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings.log_level, settings.json_logs)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        engine = make_engine()  # module engines are lazy, so the role is checked here (BUG-17)
        try:
            assert_rls_enforced(engine, settings.env)
        finally:
            engine.dispose()
        yield

    app = FastAPI(
        lifespan=lifespan,
        title="MediLens API",
        version="0.1.0",
        description="Helps patients understand their records. Illustrates; never diagnoses.",
        docs_url="/docs" if settings.docs_enabled else None,
        redoc_url=None,
        openapi_url="/openapi.json" if settings.docs_enabled else None,
        openapi_tags=[{"name": "ops", "description": "Liveness and readiness probes"}],
    )
    register_token_validator(
        get_token_validator
    )  # composition root wires identity into shared auth
    app.add_exception_handler(AppError, app_error_handler)
    app.add_exception_handler(RequestValidationError, validation_error_handler)
    app.add_exception_handler(StarletteHTTPException, http_error_handler)
    app.add_exception_handler(DataError, db_data_error_handler)
    app.add_exception_handler(Exception, unhandled_error_handler)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
        allow_headers=[
            "Authorization",
            "Content-Type",
            "If-Match",
            "Idempotency-Key",
            "X-Request-ID",
        ],
        expose_headers=["X-Request-ID", "ETag"],
    )
    app.add_middleware(SecurityHeadersMiddleware)  # wraps CORS so preflights get headers too
    app.add_middleware(RequestIdMiddleware)  # outermost: ids exist for every response

    @app.get("/healthz", tags=["ops"])
    def healthz() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/readyz", tags=["ops"])
    def readyz() -> dict[str, str]:
        # Placeholder: dependency checks (DB, Redis) arrive with their modules.
        return {"status": "ready"}

    v1 = APIRouter(prefix=API_PREFIX)
    # Register module routers here as they are implemented:
    v1.include_router(identity_router)
    v1.include_router(document_router)
    v1.include_router(extraction_api.router)
    v1.include_router(clinical_router)
    v1.include_router(fhir_router)
    v1.include_router(admin_router)
    v1.include_router(knowledge_router)
    v1.include_router(sharing_router)
    v1.include_router(patient_router)
    v1.include_router(flags_router)
    app.dependency_overrides[extraction_api.get_confirm_hook] = clinical_confirm_hook
    app.dependency_overrides[identity_api.get_dsr_stores] = dsr_stores
    app.dependency_overrides[identity_api.get_subject_erasers] = subject_erasers
    app.dependency_overrides[document_api.get_consent_gate] = consent_gate
    app.include_router(v1)
    document_validation_as_400(app)
    return app


app = create_app()
