"""Read-only production smoke test. GET requests only; no writes, uploads or real data.

Usage: python tests/smoke/prod_smoke.py --base-url https://app.example [--api-url https://api.example]
Optional bearer token: env MEDILENS_SMOKE_TOKEN (never printed). Exit 0 only if every check passes.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request

WEB_HEADERS = ("Content-Security-Policy", "Strict-Transport-Security", "X-Content-Type-Options")
NIL_UUID = "00000000-0000-0000-0000-000000000000"


def get(url: str, token: str | None = None) -> tuple[int, dict[str, str], bytes]:
    req = urllib.request.Request(url, headers={"Accept": "application/json"}, method="GET")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=10) as r:  # noqa: S310 - scheme checked in main()
            return r.status, {k.title(): v for k, v in r.headers.items()}, r.read()
    except urllib.error.HTTPError as e:
        return e.code, {k.title(): v for k, v in e.headers.items()}, e.read()


def run_checks(base: str, api: str, token: str | None = None) -> list[tuple[str, bool, str]]:
    results: list[tuple[str, bool, str]] = []

    def check(name: str, fn) -> None:
        try:
            detail = fn()
            results.append((name, detail is None, detail or "ok"))
        except Exception as e:  # noqa: BLE001 - a smoke test reports any failure, not just known ones
            results.append((name, False, f"{type(e).__name__}: {e}"))

    def status(url: str, want: int):
        def fn():
            s, _, _ = get(url)
            return None if s == want else f"expected {want}, got {s}"

        return fn

    def web_root():
        s, h, _ = get(base + "/")
        if s != 200:
            return f"expected 200, got {s}"
        missing = [x for x in WEB_HEADERS if x.title() not in h]
        return f"missing headers: {', '.join(missing)}" if missing else None

    def security_txt():
        s, _, body = get(base + "/.well-known/security.txt")
        return None if s == 200 and b"Contact:" in body else f"status {s} or no Contact field"

    def unauth_problem():
        s, h, body = get(f"{api}/v1/documents/{NIL_UUID}")
        if s != 401:
            return f"expected 401, got {s}"
        if "problem+json" not in h.get("Content-Type", ""):
            return "401 is not application/problem+json"
        return None if "status" in json.loads(body) else "problem body lacks 'status'"

    def authed_not_401():
        s, _, _ = get(f"{api}/v1/documents/{NIL_UUID}", token)
        return "token rejected (401)" if s == 401 else None  # 404 for the nil id is expected

    def openapi_hidden():
        s, _, _ = get(api + "/openapi.json")
        return None if s == 404 else f"/openapi.json exposed (status {s}); docs must be off in prod"

    check("api /healthz 200", status(api + "/healthz", 200))
    check("api /readyz 200", status(api + "/readyz", 200))
    check("web / 200 + security headers", web_root)
    check("web security.txt", security_txt)
    check("api unauthenticated /v1 -> 401 problem+json", unauth_problem)
    check("api openapi not exposed", openapi_hidden)
    if token:
        check("api token accepted", authed_not_401)
    return results


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--base-url", required=True, help="web origin, e.g. https://app.example")
    p.add_argument("--api-url", help="API origin; defaults to --base-url")
    a = p.parse_args(argv)
    base = a.base_url.rstrip("/")
    api = (a.api_url or a.base_url).rstrip("/")
    if not all(u.startswith(("http://", "https://")) for u in (base, api)):
        p.error("URLs must start with http:// or https://")
    results = run_checks(base, api, os.environ.get("MEDILENS_SMOKE_TOKEN"))
    for name, ok, detail in results:
        print(f"{'PASS' if ok else 'FAIL'} {name}: {detail}")
    return 0 if all(ok for _, ok, _ in results) else 1


if __name__ == "__main__":
    sys.exit(main())
