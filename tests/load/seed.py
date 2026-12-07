"""Seed SYNTHETIC load-test data and mint dev tokens. Local only: never point this at a shared DB.

    DATABASE_URL=postgresql+psycopg://medilens:medilens_dev@localhost:55432/medilens \
      uv run --project apps/api python tests/load/seed.py --out /tmp/medilens-k6-seed

Writes <out>/jwks.json (serve it; point MEDILENS_OIDC_JWKS_URL at it) and <out>/seed.json
(per-user token, profile and document ids; a throwaway local token: keep it out of git).
"""

import argparse
import json
import os
import time
from pathlib import Path

import jwt
import sqlalchemy as sa
from cryptography.hazmat.primitives.asymmetric import rsa

ISS, AUD = "http://localhost:8765/", "medilens-api"
REGIONS = ["chest.heart", "chest.lung.left", "chest.lung.right", "abdomen.liver", "head.brain"]

p = argparse.ArgumentParser()
p.add_argument("--out", required=True)
p.add_argument("--users", type=int, default=20)
p.add_argument("--docs", type=int, default=5, help="documents per profile")
p.add_argument("--findings", type=int, default=50, help="body findings per profile")
a = p.parse_args()

url = os.environ["DATABASE_URL"]
if "localhost" not in url and "127.0.0.1" not in url:
    raise SystemExit("refusing to seed a non-local database")
key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
jwk = {
    **jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key(), as_dict=True),
    "kid": "k6",
    "use": "sig",
    "alg": "RS256",
}
out = Path(a.out)
out.mkdir(parents=True, exist_ok=True)
(out / "jwks.json").write_text(json.dumps({"keys": [jwk]}))


def q(c: sa.Connection, sql: str, /, **kw: object) -> object:
    r = c.execute(sa.text(sql), kw)
    return r.scalar() if r.returns_rows else None


users = []
with sa.create_engine(url).begin() as c:
    # Non-owner login role so RLS applies as in production (app_rw itself is NOLOGIN).
    q(
        c,
        "DO $$ BEGIN IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname='app_load') "
        "THEN CREATE ROLE app_load LOGIN PASSWORD 'app_load' IN ROLE app_rw; END IF; END $$",
    )
    for i in range(a.users):
        sub = f"k6-user-{i}"
        uid = q(c, "INSERT INTO identity.users (external_sub) VALUES (:s) RETURNING id", s=sub)
        for ctype in ("health_data_processing", "ai_processing_overseas"):  # both gate uploads
            q(
                c,
                "INSERT INTO identity.consents (user_id, type, terms_version, given_at) "
                "VALUES (:u,:t,'v1',now())",
                u=uid,
                t=ctype,
            )
        pid = q(
            c,
            "INSERT INTO identity.patient_profiles (owner_user_id) VALUES (:u) RETURNING id",
            u=uid,
        )
        docs = []
        for d in range(a.docs):
            doc = q(
                c,
                "INSERT INTO clinical.documents (profile_id, storage_key, sha256, mime, status) "
                "VALUES (:p,:k,:h,'application/pdf','needs_review') RETURNING id",
                p=pid,
                k=f"seed/{sub}/{d}",
                h=f"seed-{i}-{d}",
            )
            run = q(
                c,
                "INSERT INTO clinical.extraction_runs (profile_id, document_id, status) "
                "VALUES (:p,:d,'needs_review') RETURNING id",
                p=pid,
                d=doc,
            )
            for f in range(10):
                q(
                    c,
                    "INSERT INTO clinical.extraction_fields "
                    "(profile_id, run_id, field_path, value, confidence, source_page) "
                    "VALUES (:p,:r,:fp,'synthetic',0.9,1)",
                    p=pid,
                    r=run,
                    fp=f"field.{f}",
                )
            docs.append(str(doc))
        for n in range(a.findings):
            cond = q(
                c,
                "INSERT INTO clinical.conditions (profile_id, status, severity) "
                "VALUES (:p,'active','mild') RETURNING id",
                p=pid,
            )
            q(
                c,
                "INSERT INTO clinical.body_findings "
                "(profile_id, condition_id, region_code, severity, observed_at) "
                "VALUES (:p,:c,:r,'mild',now())",
                p=pid,
                c=cond,
                r=REGIONS[n % len(REGIONS)],
            )
        now = int(time.time())
        claims = {
            "sub": sub,
            "iss": ISS,
            "aud": AUD,
            "iat": now,
            "exp": now + 900,
        }  # API caps at 15 min
        tok = jwt.encode({**claims, "roles": ["patient"]}, key, "RS256", {"kid": "k6"})
        users.append({"token": tok, "profile_id": str(pid), "doc_ids": docs})
(out / "seed.json").write_text(json.dumps(users))
print(f"seeded {len(users)} users x {a.docs} docs x {a.findings} findings -> {out}")
