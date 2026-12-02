"""PhiKeyShredder adapters: phi-service `DELETE /v1/profiles/{profile_id}/key` (DSR-SHRED)."""

from urllib import request as urlrequest
from uuid import UUID

import structlog

from medilens.modules.identity.domain.dsr import PhiKeyShredder
from medilens.modules.identity.infra.service_token import mint

AUDIENCE = "phi-service"
log = structlog.get_logger()


class HttpPhiKeyShredder:
    def __init__(self, base_url: str, secret: str, timeout: float = 10) -> None:
        self._url, self._secret, self._timeout = base_url.rstrip("/"), secret, timeout

    def shred(self, profile_id: UUID) -> None:
        token = mint(  # fresh single-use token, scoped to this profile
            self._secret, caller="api", audience=AUDIENCE, profiles=[str(profile_id)]
        )
        req = urlrequest.Request(  # noqa: S310 - fixed internal URL
            f"{self._url}/v1/profiles/{profile_id}/key",
            method="DELETE",
            headers={"Authorization": f"Bearer {token}"},
        )
        # urlopen raises HTTPError (an OSError) on any non-2xx status
        with urlrequest.urlopen(req, timeout=self._timeout):  # noqa: S310 - fixed internal URL
            pass


class NoopPhiKeyShredder:
    """ENV=local without a phi-service: nothing to shred."""

    def shred(self, profile_id: UUID) -> None:
        pass


def make_phi_key_shredder(env: str, url: str, secret: str) -> PhiKeyShredder:
    if url and secret:
        return HttpPhiKeyShredder(url, secret)
    if env == "local":
        log.warning("phi_service_unconfigured", effect="erasure skips key shredding")
        return NoopPhiKeyShredder()
    # fail loudly: erasure must never silently leave PHI readable
    raise RuntimeError("PHI_SERVICE_URL and PHI_SERVICE_SECRET are required outside ENV=local")
