"""Cognito AdminUserGlobalSignOut adapter (boto3, imported lazily; never called in tests).

Needs `cognito-idp:AdminUserGlobalSignOut` on the user pool for the API task role (owner action).
Without a pool id (local Keycloak) it is a no-op: the revocation cutoff still applies.
"""

import structlog

log = structlog.get_logger()


class CognitoRevoker:
    def __init__(self, user_pool_id: str) -> None:
        self._pool = user_pool_id

    def global_sign_out(self, sub: str) -> None:
        if not self._pool:
            log.info("global_sign_out_skipped", reason="no user pool configured")
            return
        import boto3

        boto3.client("cognito-idp").admin_user_global_sign_out(UserPoolId=self._pool, Username=sub)
