#!/usr/bin/env python3
"""Build one data-donation dataset version from scratch (S18-T176). Process: data/donation-pipeline.md.

Input, one of:
  --from-db    read donation.records(as_of) (migration 0016) over DONATION_DATABASE_URL: consent and
               records come from one DB snapshot. The login must be a member of donation_reader and
               not superuser/BYPASSRLS (refused unless ENV=local). The only mode for real data.
  --records    JSON lines, one confirmed record per line, extracted at --as-of. Required keys:
               `profile_id`, `record_id`. Optional: `text` (free text, dropped unless
               --include-free-text), keys ending `_date` or `date_of_birth` (ISO dates), and the
               structured keys in KEEP (kept only if numeric or a single coded token). Every other
               key is treated as a direct identifier: dropped, and its value scrubbed from `text`.
  --consented  text file, one profile id per line = ConsentService.donation_consented_profile_ids(as_of).
               File mode is for synthetic data and tests (nothing ties the two files to one snapshot).
Output: de-identified JSON lines + one manifest row appended to the registry (counts and hashes only).
Key: DONATION_HMAC_KEY env var (>= 32 bytes), from the secret store; never hard-coded or logged.

Usage: DONATION_HMAC_KEY=... DONATION_DATABASE_URL=... build_version.py --from-db --out v.jsonl
"""

import argparse
import csv
import hashlib
import hmac
import json
import os
import re
import sys
from collections import defaultdict
from datetime import date, datetime, timezone
from pathlib import Path

from medilens_ai_gateway.redaction import redact  # the one rule-based redactor (SEC-AI-02)
from sample_check import DATE_PATTERNS, PATTERNS, PHONE  # shared with the QA scan

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_REGISTRY = ROOT / "data/catalog/donation-registry.csv"
KEEP = {"region_code", "code", "code_system", "laterality", "kind", "value", "unit"}
FIELDS = [
    "version_id",
    "as_of",
    "input_sha256",
    "input_records",
    "consented_profiles",
    "output_records",
    "output_profiles",
    "excluded_records",
    "suppressed_cells",
    "k",
    "qa_sample_check",
    "signoff",
]
# shortcut: one token with no spaces still lets a one-word name through; upgrade to per-field
# allowlists (code systems, UCUM units) when the extraction schema is frozen.
_CODED = re.compile(r"[\w.:/%*^{}\[\]<>+-]{1,64}")


def _safe_keep(value) -> bool:
    """KEEP values pass only as numbers or one coded token with no PII pattern (V15-02)."""
    if isinstance(value, (int, float)):
        return True
    return (
        isinstance(value, str)
        and bool(_CODED.fullmatch(value))
        and not any(pat.search(value) for _, pat in PATTERNS)
    )


def pseudonym(value: str, key: bytes) -> str:
    if len(key) < 32:
        raise ValueError("DONATION_HMAC_KEY must be at least 32 bytes")
    return hmac.new(key, value.encode(), hashlib.sha256).hexdigest()


def _is_date(field: str) -> bool:
    return field.endswith("_date") or field == "date_of_birth"


def deidentify(record: dict, key: bytes, include_text: bool = False) -> dict:
    """Allowlist: safe KEEP values, dates -> year, ids -> HMAC, text dropped (or redacted if enabled)."""
    out = {"pid": pseudonym(record["profile_id"], key), "rid": pseudonym(record["record_id"], key)}
    text = record.get("text") or ""
    for field, value in record.items():
        if field in KEEP:
            if _safe_keep(value):
                out[field] = value
        elif _is_date(field) and value:
            out[f"{field}_year"] = date.fromisoformat(str(value)[:10]).year
        elif field not in {"profile_id", "record_id", "text"} and isinstance(value, str):
            # The redactor misses unlabelled names; the record's own identifiers we can scrub.
            if len(value.strip()) >= 3:
                text = re.sub(re.escape(value.strip()), "[IDENTIFIER]", text, flags=re.I)
    # shortcut: regex cannot catch unlabelled names, so free text is off by default (V15-03);
    # upgrade to an NER pass measured on the de-id QA set before turning it on for real data.
    if text and include_text:
        for pat in DATE_PATTERNS:
            text = pat.sub(r"\1", text)
        out["text"] = redact(PHONE.sub("[PHONE]", text))
    return out


def build(records, consented, key: bytes, k: int = 5, include_text: bool = False):
    allowed = set(consented)
    kept = [r for r in records if r.get("profile_id") in allowed]
    out = [deidentify(r, key, include_text) for r in kept]
    # Small-cell rule: a code held by fewer than k profiles is suppressed, not published.
    holders: dict[str, set[str]] = defaultdict(set)
    for o in out:
        if o.get("code"):
            holders[o["code"]].add(o["pid"])
    rare = {c for c, pids in holders.items() if len(pids) < k}
    for o in out:
        if o.get("code") in rare:
            o["code"] = None
    stats = {
        "input_records": len(records),
        "consented_profiles": len(allowed),
        "output_records": len(out),
        "output_profiles": len({o["pid"] for o in out}),
        "excluded_records": len(records) - len(kept),
        "suppressed_cells": len(rare),
        "k": k,
    }
    return out, stats


def read_snapshot(url: str, as_of: datetime) -> list[dict]:
    """Rows of donation.records(as_of) as JSON-ready dicts; refuses a BYPASSRLS login (V15-04)."""
    from medilens.core.db import assert_rls_enforced, make_engine  # R7-F1 guard
    from sqlalchemy import text

    engine = make_engine(url)
    try:
        assert_rls_enforced(engine, os.environ.get("ENV", ""))  # unset ENV counts as non-local
        with engine.connect() as conn:
            rows = conn.execute(text("SELECT * FROM donation.records(:t)"), {"t": as_of})
            return [
                {k: v if v is None or isinstance(v, str) else str(v) for k, v in r.items()}
                for r in rows.mappings()
            ]
    finally:
        engine.dispose()


def write_version(src, consented, as_of, out_path, registry, key, k=5, include_text=False) -> dict:
    """src: path to a JSON-lines file, or the JSON-lines bytes themselves."""
    raw = src if isinstance(src, bytes) else Path(src).read_bytes()
    records = [json.loads(line) for line in raw.decode().splitlines() if line.strip()]
    out, stats = build(records, consented, key, k, include_text)
    Path(out_path).write_text(
        "".join(json.dumps(o, ensure_ascii=False) + "\n" for o in out), encoding="utf-8"
    )
    registry = Path(registry)
    has_rows = registry.exists() and registry.read_text().strip()
    n = len(list(csv.DictReader(registry.open()))) if has_rows else 0
    manifest = {
        "version_id": f"donation@v{n + 1}",
        "as_of": as_of.isoformat(),
        "input_sha256": hashlib.sha256(raw).hexdigest(),
        **stats,
        "qa_sample_check": "pending",
        "signoff": "",
    }
    with registry.open("a", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=FIELDS)
        if not has_rows:
            writer.writeheader()
        writer.writerow(manifest)
    return manifest


def main(argv: list[str]) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--from-db", action="store_true", help="read donation.records() (real data)")
    src.add_argument("--records", help="JSON lines (synthetic data and tests)")
    p.add_argument("--consented", help="profile ids, one per line (with --records)")
    p.add_argument("--out", required=True)
    p.add_argument("--registry", default=str(DEFAULT_REGISTRY))
    p.add_argument("--as-of", help="ISO time of the extraction snapshot (default: now, UTC)")
    p.add_argument("--k", type=int, default=5)
    p.add_argument(
        "--include-free-text",
        action="store_true",
        help="keep redacted `text` (off by default: regex misses unlabelled names; needs DPO sign-off)",
    )
    a = p.parse_args(argv)
    key = os.environ.get("DONATION_HMAC_KEY", "").encode()
    if len(key) < 32:
        print("DONATION_HMAC_KEY missing or shorter than 32 bytes", file=sys.stderr)
        return 2
    as_of = datetime.fromisoformat(a.as_of) if a.as_of else datetime.now(timezone.utc)
    if a.from_db:
        url = os.environ.get("DONATION_DATABASE_URL", "")
        if not url:
            print("DONATION_DATABASE_URL missing", file=sys.stderr)
            return 2
        rows = read_snapshot(url, as_of)
        src: bytes | str = "".join(json.dumps(r) + "\n" for r in rows).encode()
        ids = sorted({r["profile_id"] for r in rows})  # same snapshot as the records
    elif not a.consented:
        p.error("--records needs --consented")
    else:
        src = a.records
        ids = [x.strip() for x in Path(a.consented).read_text().splitlines() if x.strip()]
    m = write_version(src, ids, as_of, a.out, a.registry, key, a.k, a.include_free_text)
    print(json.dumps(m))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
