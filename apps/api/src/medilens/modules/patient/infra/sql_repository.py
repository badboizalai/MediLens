import json
import logging
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from medilens.core.db import scope_to_profiles
from medilens.modules.patient.domain.models import Anatomy

log = logging.getLogger(__name__)


class SqlPatientRepository:
    def __init__(self, session: Session) -> None:
        self._s = session

    def owned_profile(self, subject: str, profile_id: UUID) -> UUID | None:
        return self._s.execute(
            text(
                "SELECT u.id FROM identity.users u "
                "JOIN identity.patient_profiles p ON p.owner_user_id = u.id "
                "WHERE u.external_sub = :s AND u.deleted_at IS NULL "
                "AND p.id = :p AND p.deleted_at IS NULL"
            ),
            {"s": subject, "p": profile_id},
        ).scalar()

    def get_anatomy(self, profile_id: UUID) -> Anatomy:
        row = self._s.execute(
            text(
                "SELECT organ_status, devices, variants FROM identity.patient_profiles "
                "WHERE id = :p"
            ),
            {"p": profile_id},
        ).one()
        return {"organ_status": row[0], "devices": row[1], "variants": row[2]}

    def set_anatomy(self, profile_id: UUID, anatomy: Anatomy) -> None:
        self._s.execute(
            text(
                "UPDATE identity.patient_profiles SET organ_status = CAST(:o AS jsonb), "
                "devices = CAST(:d AS jsonb), variants = CAST(:v AS jsonb) WHERE id = :p"
            ),
            {
                "o": json.dumps(anatomy["organ_status"]),
                "d": json.dumps(anatomy["devices"]),
                "v": json.dumps(anatomy["variants"]),
                "p": profile_id,
            },
        )

    def audit(self, actor_id: UUID, action: str, profile_id: UUID) -> None:
        self._s.execute(
            text(
                "INSERT INTO audit.audit_events (actor_id, action, resource_type, resource_id) "
                "VALUES (:a, :act, 'profile', :r)"
            ),
            {"a": actor_id, "act": action, "r": profile_id},
        )

    def record_viewer_open(self, profile_id: UUID) -> None:
        """One row per profile per UTC day (PK); the first open of the day wins.

        Best effort: a failure here must never break the anatomy read, so it runs in a savepoint
        and is logged without ids.
        """
        try:
            with self._s.begin_nested():
                scope_to_profiles(self._s, [profile_id])  # the insert is under RLS by profile_id
                self._s.execute(
                    text(
                        "INSERT INTO identity.viewer_opens (profile_id, opened_on) "
                        "VALUES (:p, (now() AT TIME ZONE 'UTC')::date) ON CONFLICT DO NOTHING"
                    ),
                    {"p": profile_id},
                )
        except SQLAlchemyError:
            log.warning("viewer.opened not recorded", exc_info=False)
