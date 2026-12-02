"""Cross-user IDOR probe against the running API, using ids from seed.py.

Every operation with a path id is called with B's ids (and the admin grant) as patient A and as
the admin, with a schema-valid body. Anything but 401/403/404 is a leak. Positive control: B's own
GETs (C's for shared views) must not be 403/404, otherwise the ids are wrong and the probe proves nothing.
Usage: uv run --project apps/api python tests/dast/idor_probe.py BASE_URL OUT_DIR  (exit 1 = leak)
"""

import json
import sys
from pathlib import Path

import httpx

base, out = sys.argv[1], Path(sys.argv[2])
ids = json.loads((out / "ids.json").read_text())
tok = {a: (out / f"token_{a}").read_text() for a in ("a", "b", "c", "admin")}
victim = ids["b"] | {"grant_id": ids["admin"]["grant_id"], "page_no": "1"}
BODIES = {  # schema-valid, synthetic; keyed by (method, path template)
    ("post", "/v1/profiles/{profile_id}/documents"): {
        "content_type": "application/pdf",
        "size_bytes": 1000,
    },
    ("patch", "/v1/documents/{document_id}/fields/{field_id}"): {"user_value": "synthetic"},
    ("post", "/v1/profiles/{profile_id}/reported-findings"): {"text": "synthetic knee pain"},
    ("post", "/v1/profiles/{profile_id}/knowledge/search"): {"query": "synthetic"},
    ("post", "/v1/profiles/{profile_id}/shares"): {
        "grantee_user_id": ids["a"]["user_id"],
        "expires_in_hours": 1,
    },
}
DENIED = {401, 403, 404}

with httpx.Client(base_url=base, timeout=10) as api:

    def call(actor: str, method: str, path: str, body: object = None) -> int:
        h = {"Authorization": f"Bearer {tok[actor]}"}
        try:
            with api.stream(method, path, json=body, headers=h) as r:  # headers only: events is SSE
                return r.status_code
        except httpx.TransportError:
            return 0  # server dropped the connection: it got past authz into I/O

    spec = api.get("/openapi.json").json()
    ops = [  # /v1/me/* is the caller's own data: no foreign id to substitute
        (t, m)
        for t, item in spec["paths"].items()
        if "{" in t and not t.startswith("/v1/me/")
        for m in item
    ]
    leaks, rows = [], []
    for t, m in ops:  # controls first: the attacks below may revoke or edit B's data
        if m == "get" and not t.startswith("/v1/admin/"):
            owner = "c" if t.startswith("/v1/shared/") else "b"  # shared views are grantee-only
            rows.append((f"{owner}(control)", "GET", t, call(owner, "get", t.format(**victim))))
            if rows[-1][-1] in {0, 403, 404}:
                leaks.append((*rows[-1], "control failed: ids not reachable by owner"))
    for t, m in ops:
        for actor in ("a", "admin"):
            if actor == "admin" and t.startswith("/v1/admin/"):
                continue  # the admin's own grant is the legitimate path, checked below
            rows.append(
                (actor, m.upper(), t, call(actor, m, t.format(**victim), BODIES.get((m, t))))
            )
            if rows[-1][-1] not in DENIED:
                leaks.append(rows[-1])
    grant = f"/v1/admin/break-glass/{ids['admin']['grant_id']}/documents"
    r = api.get(grant, headers={"Authorization": f"Bearer {tok['admin']}"})
    rows.append(("admin(grant)", "GET", grant, r.status_code))
    if r.status_code != 200 or [d["id"] for d in r.json()] != [ids["b"]["document_id"]]:
        leaks.append((*rows[-1], "active grant must list exactly B's document"))

for row in rows:
    print(*row, sep="\t")
print(f"\nprobes={len(rows)} leaks={len(leaks)}")
for leak in leaks:
    print("LEAK", *leak, sep="\t")
sys.exit(1 if leaks else 0)
