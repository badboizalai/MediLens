from alembic import command
from alembic.config import Config
from medilens.core.db import make_engine, make_session_factory
from medilens.modules.identity.application.consent_service import ConsentService
from medilens.modules.identity.infra.dsr_repository import SqlDsrRepository
from sqlalchemy import text


def test_0019_keeps_latest_duplicate_active(pg_url: str, alembic_cfg: Config) -> None:
    command.upgrade(alembic_cfg, "0018")
    engine = make_engine(pg_url)
    sessions = make_session_factory(engine)
    with sessions.begin() as s:
        uid = s.execute(
            text("INSERT INTO identity.users (external_sub) VALUES ('sub-dup') RETURNING id")
        ).scalar_one()
        for _ in range(2):
            s.execute(
                text(
                    "INSERT INTO identity.consents (user_id, type, terms_version, given_at) "
                    "VALUES (:u, 'data_donation', 'v1', now())"
                ),
                {"u": uid},
            )
    command.upgrade(alembic_cfg, "0019")
    with sessions.begin() as s:
        rows = s.execute(
            text("SELECT id, withdrawn_at FROM identity.consents WHERE user_id = :u ORDER BY id"),
            {"u": uid},
        ).all()
        active = [r.id for r in rows if r.withdrawn_at is None]
        assert active == [rows[-1].id]
        assert ConsentService(SqlDsrRepository(s)).granted("sub-dup", "data_donation") is True
    engine.dispose()
    command.downgrade(alembic_cfg, "base")
