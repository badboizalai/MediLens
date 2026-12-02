from __future__ import annotations

import json
import logging
import secrets

from medilens_phi.crypto import Encryptor
from medilens_phi.repository import ProfileKeyRepository, SubjectRecord, SubjectRepository

audit = logging.getLogger("medilens_phi.audit")

PHI_FIELDS = ("display_name", "birth_date", "phone", "email")


class SubjectNotFound(Exception):
    pass


class ProfileKeyDestroyed(Exception):
    """The profile's data key was crypto-shredded (or is missing): its records are unreadable."""


def _aad(subject_key: str, field: str = "") -> bytes:
    return f"{subject_key}|{field}".encode()


def _profile_aad(profile_id: str) -> bytes:
    return f"profile|{profile_id}".encode()


class SubjectService:
    def __init__(
        self, repo: SubjectRepository, keys: ProfileKeyRepository, encryptor: Encryptor
    ) -> None:
        self._repo = repo
        self._keys = keys
        self._enc = encryptor

    def _profile_dek(self, profile_id: str, *, create: bool = False) -> bytes:
        aad = _profile_aad(profile_id)
        wrapped = self._keys.get(profile_id)
        if wrapped is None and create:
            # Unwrap whatever was stored: a concurrent create may have won the race.
            fresh = self._enc.wrap(self._enc.new_data_key(), aad)
            wrapped = self._keys.put_if_absent(profile_id, fresh)
        if wrapped is None:
            raise ProfileKeyDestroyed(profile_id)
        return self._enc.unwrap(wrapped, aad)

    def create(self, profile_id: str, values: dict[str, str | None]) -> str:
        key = "sub_" + secrets.token_urlsafe(24)
        try:
            dek = self._profile_dek(profile_id, create=True)
        except ProfileKeyDestroyed:
            audit.info("phi.create profile_id=%s outcome=key_destroyed", profile_id)
            raise
        fields = {
            name: self._enc.encrypt(dek, json.dumps(v).encode(), _aad(key, name))
            for name, v in values.items()
            if name in PHI_FIELDS and v is not None
        }
        self._repo.add(SubjectRecord(key, profile_id, fields))
        audit.info("phi.create subject_key=%s profile_id=%s", key, profile_id)
        return key

    def get(self, key: str) -> dict[str, str | None]:
        rec = self._repo.get(key)
        if rec is None:
            audit.info("phi.read subject_key=%s outcome=not_found", key)
            raise SubjectNotFound(key)
        try:
            dek = self._profile_dek(rec.profile_id)
        except ProfileKeyDestroyed:
            audit.info("phi.read subject_key=%s outcome=key_destroyed", key)
            raise
        out: dict[str, str | None] = dict.fromkeys(PHI_FIELDS)
        for name, blob in rec.fields.items():
            out[name] = json.loads(self._enc.decrypt(dek, blob, _aad(key, name)))
        audit.info("phi.read subject_key=%s outcome=ok", key)
        return out

    def delete(self, key: str) -> None:
        """Delete one subject row. Whole-profile erasure is shred_profile."""
        if not self._repo.delete(key):
            audit.info("phi.delete subject_key=%s outcome=not_found", key)
            raise SubjectNotFound(key)
        audit.info("phi.delete subject_key=%s outcome=ok", key)

    def shred_profile(self, profile_id: str) -> bool:
        """Crypto-shred: destroy the wrapped DEK so every copy of the profile's ciphertext is dead.

        Idempotent: returns False when there was no key left to destroy.
        """
        destroyed = self._keys.destroy(profile_id)
        outcome = "destroyed" if destroyed else "noop"
        audit.info("phi.shred profile_id=%s outcome=%s", profile_id, outcome)
        return destroyed
