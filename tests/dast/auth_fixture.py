"""Throwaway IdP for DAST: serves a JWKS for a fresh RSA key and writes signed synthetic-user tokens.

The API still runs its real TokenValidator (iss/aud/exp/alg checks); only the key source is local.
Run with the API venv: uv run --project apps/api python tests/dast/auth_fixture.py OUT_DIR
Writes OUT_DIR/token_{a,b,c,admin} (2h; patients A, B, share grantee C, admin), OUT_DIR/token (= A, for ZAP) and
OUT_DIR/subs.json (subject per actor, for seed.py). Never commit them.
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
ADMIN_ROLE = os.environ.get("MEDILENS_ADMIN_ROLE", "medilens-admin")  # same default as the API
ACTORS = {"a": ["patient"], "b": ["patient"], "c": ["patient"], "admin": [ADMIN_ROLE]}

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
jwk = {
    **json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key())),
    "kid": "dast",
    "use": "sig",
    "alg": "RS256",
}
subs = {}
for actor, roles in ACTORS.items():
    subs[actor] = str(uuid.uuid4())
    claims = {
        "sub": subs[actor],
        "iss": ISS,
        "aud": AUD,
        "iat": int(time.time()),
        "exp": int(time.time()) + 900,  # API caps token lifetime at 15 min (SEC-ID-04)
        "realm_access": {"roles": roles},
    }
    (out / f"token_{actor}").write_text(jwt.encode(claims, key, "RS256", {"kid": "dast"}))
    (out / f"token_{actor}").chmod(0o600)
(out / "token").write_bytes((out / "token_a").read_bytes())
(out / "token").chmod(0o600)
(out / "subs.json").write_text(json.dumps(subs))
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
