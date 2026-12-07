"""Seed synthetic data for the DAST run so fuzzing and IDOR probes reach real resources.

Run after auth_fixture.py and with the API up, from the repo root with the API venv:
  DATABASE_URL=<superuser url> MEDILENS_S3_ENDPOINT_URL=... uv run --project apps/api python tests/dast/seed.py BASE_URL OUT_DIR
Per patient A and B: user, ai_processing_overseas consent, profile, document (needs_review) with
an extraction run and field, a finding, the synthetic PDF and page 1 image in S3. User C is the share grantee.
Via the API: B shares to C, admin opens a break-glass grant on B. Writes OUT_DIR/ids.json and a
schemathesis config per actor (OUT_DIR/fuzz-{a,admin}.toml) pinning path ids to that actor's data.
All values are synthetic.
"""

import json
import os
import sys
from pathlib import Path

import boto3
import httpx
from sqlalchemy import create_engine, text

base, out = sys.argv[1], Path(sys.argv[2])
subs = json.loads((out / "subs.json").read_text())
tok = {a: (out / f"token_{a}").read_text() for a in ("a", "b", "admin")}
engine = create_engine(os.environ["DATABASE_URL"])
s3 = boto3.client(
    "s3", endpoint_url=os.environ["MEDILENS_S3_ENDPOINT_URL"], region_name="ap-southeast-1"
)
for bucket in ("medilens-quarantine", "medilens-phi"):  # StorageSettings defaults
    s3.create_bucket(
        Bucket=bucket, CreateBucketConfiguration={"LocationConstraint": "ap-southeast-1"}
    )
    s3.put_bucket_versioning(
        Bucket=bucket, VersioningConfiguration={"Status": "Enabled"}
    )  # SEC-AP-07a VersionId pin
PDF = b"%PDF-1.4\n% synthetic DAST document\n%%EOF\n"
ids: dict[str, dict[str, str]] = {}


def one(c, sql: str, **p: object) -> str:  # type: ignore[no-untyped-def]
    return str(c.execute(text(sql), p).scalar_one())


with engine.begin() as c:
    users = {
        a: one(c, "INSERT INTO identity.users (external_sub) VALUES (:s) RETURNING id", s=s)
        for a, s in subs.items()
    }
    for a in ("a", "b"):
        u = users[a]
        c.execute(
            text(
                "INSERT INTO identity.consents (user_id, type, terms_version, given_at) "
                "VALUES (:u, 'ai_processing_overseas', 'v1', now())"
            ),
            {"u": u},
        )
        p = one(
            c, "INSERT INTO identity.patient_profiles (owner_user_id) VALUES (:u) RETURNING id", u=u
        )
        d = one(
            c,
            "INSERT INTO clinical.documents (profile_id, storage_key, sha256, mime, status) "
            "VALUES (:p, :k, 'h', 'application/pdf', 'needs_review') RETURNING id",
            p=p,
            k=f"{p}/synthetic.pdf",
        )
        r = one(
            c,
            "INSERT INTO clinical.extraction_runs (profile_id, document_id, status) "
            "VALUES (:p, :d, 'needs_review') RETURNING id",
            p=p,
            d=d,
        )
        f = one(
            c,
            "INSERT INTO clinical.extraction_fields "
            "(profile_id, run_id, field_path, value, confidence, source_page) "
            "VALUES (:p, :r, 'encounter.date', 'synthetic', 0.95, 1) RETURNING id",
            p=p,
            r=r,
        )
        cond = one(
            c,
            "INSERT INTO clinical.conditions (profile_id, unit_code, label) "
            "VALUES (:p, 'oncology', 'synthetic') RETURNING id",
            p=p,
        )
        c.execute(
            text(
                "INSERT INTO clinical.body_findings (profile_id, condition_id, region_code) "
                "VALUES (:p, :c, 'liver')"
            ),
            {"p": p, "c": cond},
        )
        up = one(  # open CT upload (ZIP, pending): target of /v1/ct-uploads/{upload_id}/*
            c,
            "INSERT INTO clinical.documents (profile_id, storage_key, sha256, mime, status) "
            "VALUES (:p, :k, '', 'application/zip', 'uploaded-pending') RETURNING id",
            p=p,
            k=f"{p}/synthetic-ct.zip",
        )
        s3.put_object(Bucket="medilens-quarantine", Key=f"{p}/synthetic.pdf", Body=PDF)
        s3.put_object(Bucket="medilens-phi", Key=f"pre/{d}/0001.png", Body=b"synthetic")
        ids[a] = {"user_id": u, "profile_id": p, "document_id": d, "field_id": f, "upload_id": up}
    ids["c"] = {"user_id": users["c"]}

with httpx.Client(base_url=base, timeout=10) as api:

    def post(actor: str, path: str, body: dict[str, object]) -> str:
        r = api.post(path, json=body, headers={"Authorization": f"Bearer {tok[actor]}"})
        r.raise_for_status()
        return str(r.json()["id"])

    for a in ("a", "b"):
        ids[a]["share_id"] = post(
            a,
            f"/v1/profiles/{ids[a]['profile_id']}/shares",
            {"grantee_user_id": users["c"], "expires_in_hours": 24},
        )
    ids["admin"] = {
        "grant_id": post(
            "admin",
            "/v1/admin/break-glass",
            {"profile_id": ids["b"]["profile_id"], "reason": "DAST synthetic break-glass probe"},
        )
    }

(out / "ids.json").write_text(json.dumps(ids, indent=2))
for actor, pins in (
    ("a", ids["a"]),
    ("admin", ids["admin"] | {"profile_id": ids["b"]["profile_id"]}),
):
    lines = [f'"path.{k}" = "{v}"' for k, v in pins.items() if k != "user_id"]
    (out / f"fuzz-{actor}.toml").write_text("[parameters]\n" + "\n".join(lines) + "\n")
print(json.dumps(ids, indent=2))
