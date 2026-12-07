"""BR-030: a share expires at creation time + the requested hours, and never lives longer than the cap.

No database: the service gets a fake repository and an injected clock.
The BRD names a 90-day maximum and a 7-day default; the code caps at 7 days and has no default
(see docs/qa/br-traceability.md). These tests pin what the code does today.
"""

from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

from medilens.modules.sharing.application.service import SharingService
from medilens.modules.sharing.domain.models import MAX_EXPIRES_HOURS, Grant

T0 = datetime(2026, 10, 24, 12, 0, tzinfo=timezone.utc)
OWNER, PROFILE, GRANTEE = uuid4(), uuid4(), uuid4()


class FakeRepo:
    def __init__(self) -> None:
        self.inserted: list[datetime] = []

    def resolve_user(self, subject: str) -> UUID:
        return OWNER

    def scope_to_owned(self, user_id: UUID) -> None: ...
    def owns(self, user_id: UUID, profile_id: UUID) -> bool:
        return True

    def user_exists(self, user_id: UUID) -> bool:
        return True

    def insert(self, profile_id: UUID, grantee: UUID, scope: str, expires_at: datetime) -> Grant:
        self.inserted.append(expires_at)
        return Grant(uuid4(), profile_id, grantee, scope, expires_at, None)

    def audit(self, actor_id: UUID, action: str, share_id: UUID) -> None: ...
    def commit(self) -> None: ...


def _create(hours: int) -> Grant:
    service = SharingService(FakeRepo(), authorizer=None, clock=lambda: T0)  # type: ignore[arg-type]
    return service.create("alice", PROFILE, GRANTEE, hours)


def test_br_030_expiry_is_creation_time_plus_requested_hours() -> None:
    assert _create(24).expires_at == T0 + timedelta(hours=24)


def test_br_030_expiry_is_capped_even_if_a_caller_asks_for_90_days() -> None:
    assert _create(90 * 24).expires_at == T0 + timedelta(hours=MAX_EXPIRES_HOURS)
