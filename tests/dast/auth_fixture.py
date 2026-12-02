"""Throwaway IdP for DAST: serves a JWKS for a fresh RSA key and writes a signed synthetic-user token.

The API still runs its real TokenValidator (iss/aud/exp/alg checks); only the key source is local.
Run with the API venv: uv run --project apps/api python tests/dast/auth_fixture.py OUT_DIR
OUT_DIR/token is a 2h token for a synthetic user; never commit it.
"""

import http.server
import json
import os
import sys
import time
import uuid
from pathlib import Path

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa

PORT = 8099
ISS, AUD = "http://127.0.0.1:8099/realms/medilens", "medilens-api"
ROLES = os.environ.get("DAST_ROLES", "patient").split(",")

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
jwk = {
    **json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key())),
    "kid": "dast",
    "use": "sig",
    "alg": "RS256",
}
claims = {
    "sub": str(uuid.uuid4()),
    "iss": ISS,
    "aud": AUD,
    "exp": int(time.time()) + 7200,
    "realm_access": {"roles": ROLES},
}
(out / "token").write_text(jwt.encode(claims, key, "RS256", {"kid": "dast"}))
(out / "token").chmod(0o600)
body = json.dumps({"keys": [jwk]}).encode()


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802 - http.server API
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args: object) -> None:
        pass


http.server.HTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
