"""Grant, list, withdraw and check purpose consents. Grant/withdraw commit their own transaction.

Rows are never updated except withdrawn_at: a re-grant inserts a new row, so the table keeps the
history. The current state of a type is its newest row (ids are UUIDv7, time-ordered)."""

from datetime import datetime
from typing import Any
from uuid import UUID

from medilens.modules.identity.domain.dsr import ConsentNotFound, DsrRepository, UserNotFound


class ConsentService:
    def __init__(self, repo: DsrRepository) -> None:
        self._repo = repo

    def _user(self, subject: str) -> UUID:
        user = self._repo.resolve(subject)
        if user is None:
            raise UserNotFound("Account not found.")
        return user

    def current(self, subject: str) -> list[dict[str, Any]]:
        latest = {c["type"]: c for c in self._repo.consents(self._user(subject))}  # ORDER BY id
        return list(latest.values())

    def granted(self, subject: str, consent_type: str) -> bool:
        """False when never given, withdrawn, or the account is unknown."""
        user = self._repo.resolve(subject)
        if user is None:
            return False
        rows = [c for c in self._repo.consents(user) if c["type"] == consent_type]
        return bool(rows) and rows[-1]["withdrawn_at"] is None

    def donation_consented_profile_ids(self, as_of: datetime) -> list[UUID]:
        """Internal (donation pipeline, S18-T176); never exposed over HTTP. Profiles whose owner
        had an active data_donation consent at as_of (the dataset snapshot time), so a withdrawal
        only drops them from later dataset versions. Deleted and minor profiles are excluded."""
        return self._repo.donation_profile_ids(as_of)

    def grant(self, subject: str, consent_type: str, terms_version: str) -> dict[str, Any]:
        """Idempotent for an active consent with the same terms_version."""
        user = self._user(subject)
        row = self._repo.grant(user, consent_type, terms_version)
        self._repo.audit(user, "consent.grant", row["id"])
        self._repo.commit()
        return row

    def withdraw(self, subject: str, consent_type: str) -> datetime:
        """Idempotent. Stops new processing for that purpose; never deletes data."""
        user = self._user(subject)
        at = self._repo.withdraw(user, consent_type)
        if at is None:
            raise ConsentNotFound("No such consent.")
        self._repo.audit(user, "dsr.consent_withdraw", None)
        self._repo.commit()
        return at
