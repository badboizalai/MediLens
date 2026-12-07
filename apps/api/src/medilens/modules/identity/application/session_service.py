"""Sign out all devices (SEC-ID-07). The subject always comes from the verified token."""

import time
from collections.abc import Callable
from typing import Protocol

from medilens.core.errors import AppError
from medilens.modules.identity.domain.dsr import DsrRepository


class SessionRevoker(Protocol):
    def global_sign_out(self, sub: str) -> None: ...


class RevocationStore(Protocol):
    def revoke(self, sub: str, at: int) -> None: ...
    def revoked_after(self, sub: str) -> int | None: ...


class SignOutUnavailable(AppError):
    status = 502
    code = "MEDILENS-502"
    slug = "sign-out-unavailable"
    title = "Sign-out unavailable"


class SessionService:
    def __init__(
        self,
        repo: DsrRepository,
        revoker: SessionRevoker,
        store: RevocationStore,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self._repo, self._revoker, self._store, self._clock = repo, revoker, store, clock

    def sign_out_all(self, sub: str) -> None:
        # Cutoff first: access tokens die even if the IdP call below fails; a retry is safe.
        self._store.revoke(sub, int(self._clock()))
        self._repo.audit(self._repo.resolve(sub), "auth.sign_out_all", None)
        self._repo.commit()
        try:
            self._revoker.global_sign_out(sub)
        except Exception as exc:
            raise SignOutUnavailable("Could not revoke refresh tokens; try again.") from exc
