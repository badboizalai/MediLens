"""Validate an OIDC access token and map it to a Principal (API only validates; PKCE lives in web/BFF).

Rule (always): RS256 + known `kid`, `exp`/`iat`/`iss`/`sub` present, `exp - iat` <= 15 min, `iss` == configured issuer, and any
`token_use` other than "access" (e.g. a Cognito ID token) is rejected. Then, by profile:
- `client_ids` configured (Cognito, required outside local): `token_use` == "access" and
  `client_id` in the allowlist; `aud` is not checked because Cognito access tokens have none.
A token whose `iat` is at or before the subject's sign-out-all cutoff (SEC-ID-07) is rejected.
- `client_ids` empty (local Keycloak / DAST IdP only): `aud` == configured audience.
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import jwt

from medilens.shared.auth import InvalidToken, Principal

MAX_TOKEN_LIFETIME_SECONDS = 900  # SEC-ID-04: matches the 15-minute Cognito access-token validity

# Resolves the signing key for a token's `kid`; raises KeyError if unknown.
KeyResolver = Callable[[str], Any]


@dataclass(frozen=True)
class ValidatorConfig:
    issuer: str
    audience: str
    algorithms: tuple[str, ...] = ("RS256",)
    roles_claims: tuple[str, ...] = ("realm_access.roles", "cognito:groups", "roles")
    leeway_seconds: int = 30
    client_ids: tuple[str, ...] = ()  # non-empty selects the Cognito access-token rule


def _dig(claims: dict[str, Any], path: str) -> Any:
    if path in claims:  # literal key, e.g. "cognito:groups"
        return claims[path]
    cur: Any = claims
    for part in path.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return None
        cur = cur[part]
    return cur


class TokenValidator:
    def __init__(
        self,
        config: ValidatorConfig,
        resolve_key: KeyResolver,
        revoked_after: Callable[[str], int | None] = lambda _sub: None,
    ) -> None:
        self._cfg = config
        self._resolve_key = resolve_key
        self._revoked_after = revoked_after  # SEC-ID-07: sign-out-all cutoff for the subject

    def validate(self, token: str) -> Principal:
        cfg = self._cfg
        try:
            header = jwt.get_unverified_header(token)
            alg = header.get("alg")
            kid = header.get("kid")
            if alg not in cfg.algorithms or not kid:  # blocks alg=none / HS confusion
                raise InvalidToken("unsupported alg or missing kid")
            claims = jwt.decode(
                token,
                key=self._resolve_key(kid),
                algorithms=list(cfg.algorithms),
                issuer=cfg.issuer,
                audience=None if cfg.client_ids else cfg.audience,
                leeway=cfg.leeway_seconds,
                options={"require": ["exp", "iat", "iss", "sub"], "verify_aud": not cfg.client_ids},
            )
            if claims["exp"] - claims["iat"] > MAX_TOKEN_LIFETIME_SECONDS:
                raise InvalidToken("lifetime exceeds cap")
            if claims.get("token_use", "access") != "access":
                raise InvalidToken("not an access token")
            if cfg.client_ids and (
                claims.get("token_use") != "access" or claims.get("client_id") not in cfg.client_ids
            ):
                raise InvalidToken("token_use or client_id not allowed")
            cutoff = self._revoked_after(str(claims["sub"]))
            if cutoff is not None and claims["iat"] <= cutoff:
                raise InvalidToken("issued before sign-out of all devices")
        except InvalidToken:
            raise
        except (jwt.PyJWTError, KeyError, ValueError) as exc:
            raise InvalidToken(type(exc).__name__) from exc
        return Principal(sub=str(claims["sub"]), roles=self._roles(claims))

    def _roles(self, claims: dict[str, Any]) -> frozenset[str]:
        found: set[str] = set()
        for path in self._cfg.roles_claims:
            value = _dig(claims, path)
            if isinstance(value, list):
                found.update(str(v) for v in value)
        return frozenset(found)
