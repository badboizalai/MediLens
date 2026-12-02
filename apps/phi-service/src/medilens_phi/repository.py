from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass
class SubjectRecord:
    subject_key: str
    profile_id: str
    fields: dict[str, bytes]  # field name -> ciphertext under the profile's data key


class SubjectRepository(Protocol):
    def add(self, record: SubjectRecord) -> None: ...
    def get(self, subject_key: str) -> SubjectRecord | None: ...
    def delete(self, subject_key: str) -> bool: ...


class ProfileKeyRepository(Protocol):
    """Wrapped per-profile DEKs, stored apart from ciphertext so a data backup never holds them."""

    def get(self, profile_id: str) -> bytes | None: ...
    def put(self, profile_id: str, wrapped_data_key: bytes) -> None: ...
    def destroy(self, profile_id: str) -> bool: ...
    def is_shredded(self, profile_id: str) -> bool: ...


class InMemorySubjectRepository:
    def __init__(self) -> None:
        self._rows: dict[str, SubjectRecord] = {}

    def add(self, record: SubjectRecord) -> None:
        self._rows[record.subject_key] = record

    def get(self, subject_key: str) -> SubjectRecord | None:
        return self._rows.get(subject_key)

    def delete(self, subject_key: str) -> bool:
        return self._rows.pop(subject_key, None) is not None


class InMemoryProfileKeyRepository:
    def __init__(self) -> None:
        self._keys: dict[str, bytes] = {}
        self._shredded: set[str] = set()  # tombstones: a shredded profile never gets a new DEK

    def get(self, profile_id: str) -> bytes | None:
        return self._keys.get(profile_id)

    def put(self, profile_id: str, wrapped_data_key: bytes) -> None:
        self._keys[profile_id] = wrapped_data_key

    def destroy(self, profile_id: str) -> bool:
        self._shredded.add(profile_id)
        return self._keys.pop(profile_id, None) is not None

    def is_shredded(self, profile_id: str) -> bool:
        return profile_id in self._shredded


class SqlSubjectRepository:
    """TODO(S4-T34b): SQLAlchemy implementation on the isolated PHI database."""

    def __init__(self, *_: object, **__: object) -> None:
        raise NotImplementedError("SQL repository pending (S4-T34b)")
