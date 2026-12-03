from collections.abc import Iterator
from dataclasses import dataclass
from uuid import UUID

import pytest
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.testclient import TestClient
from medilens.core.db import make_engine, make_session_factory
from medilens.core.errors import AppError, app_error_handler, validation_error_handler
from medilens.modules.patient.api import router as patient_router
from medilens.shared.auth import Principal, get_current_user, get_token_validator
from sqlalchemy import Engine, event, text

from tests.db.conftest import alembic_cfg, migrated_url, pg_url  # noqa: F401


@dataclass
class Env:
    client: TestClient
    anon: TestClient
    engine: Engine
    current: dict[str, str]
    alice_profile: UUID
    bob_profile: UUID

    def query(self, sql: str, **params: object) -> list[tuple[object, ...]]:
        with self.engine.connect() as c:
            return [tuple(r) for r in c.execute(text(sql), params)]


@pytest.fixture
def env(migrated_url: str) -> Iterator[Env]:  # noqa: F811
    engine = make_engine(migrated_url)
    profiles = []
    with engine.begin() as c:
        for sub in ("alice", "bob"):
            uid = c.execute(
                text("INSERT INTO identity.users (external_sub) VALUES (:s) RETURNING id"),
                {"s": sub},
            ).scalar_one()
            profiles.append(
                c.execute(
                    text(
                        "INSERT INTO identity.patient_profiles (owner_user_id) "
                        "VALUES (:u) RETURNING id"
                    ),
                    {"u": uid},
                ).scalar_one()
            )

    app_engine = make_engine(migrated_url)

    @event.listens_for(app_engine, "begin")
    def _as_app_rw(conn):  # type: ignore[no-untyped-def]
        conn.exec_driver_sql("SET LOCAL ROLE app_rw")  # like the real login role

    factory = make_session_factory(app_engine)
    current = {"sub": "alice"}

    def make_client(authenticated: bool) -> TestClient:
        app = FastAPI()
        app.add_exception_handler(AppError, app_error_handler)
        app.add_exception_handler(RequestValidationError, validation_error_handler)
        app.include_router(patient_router.router, prefix="/v1")
        app.dependency_overrides[patient_router.get_session_factory] = lambda: factory
        app.dependency_overrides[get_token_validator] = lambda: None
        if authenticated:
            app.dependency_overrides[get_current_user] = lambda: Principal(sub=current["sub"])
        return TestClient(app)

    yield Env(make_client(True), make_client(False), engine, current, *profiles)
    app_engine.dispose()
    engine.dispose()
