from __future__ import annotations

import threading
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
    """Wrapped per-profile DEKs, stored apart from ciphertext so a data backup never holds them.

    put_if_absent is atomic: it stores the key only if the profile has none and is not
    tombstoned, and returns the wrapped key actually stored (the winner's, under a race),
    or None when the profile was shredded. A SQL implementation must do the tombstone check,
    INSERT ... ON CONFLICT DO NOTHING and the re-select in one transaction; destroy must
    write the tombstone and delete the key in one transaction.
    """

    def get(self, profile_id: str) -> bytes | None: ...
    def put_if_absent(self, profile_id: str, wrapped_data_key: bytes) -> bytes | None: ...
    def destroy(self, profile_id: str) -> bool: ...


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
        self._lock = threading.Lock()  # sync endpoints run in a threadpool

    def get(self, profile_id: str) -> bytes | None:
        return self._keys.get(profile_id)

    def put_if_absent(self, profile_id: str, wrapped_data_key: bytes) -> bytes | None:
        with self._lock:
            if profile_id in self._shredded:
                return None
            return self._keys.setdefault(profile_id, wrapped_data_key)

    def destroy(self, profile_id: str) -> bool:
        with self._lock:
            self._shredded.add(profile_id)
            return self._keys.pop(profile_id, None) is not None


class SqlSubjectRepository:
    """TODO(S4-T34b): SQLAlchemy implementation on the isolated PHI database."""

    def __init__(self, *_: object, **__: object) -> None:
        raise NotImplementedError("SQL repository pending (S4-T34b)")
