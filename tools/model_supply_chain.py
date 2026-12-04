"""Model supply-chain checks for ml/registry/models.toml (S24-T236).

Usage:
  python tools/model_supply_chain.py ml/registry/models.toml
  python tools/model_supply_chain.py ml/registry/models.toml --verify <entry-id> <weights-file>

Policy: docs/mlops/model-supply-chain.md. Exit 1 on any finding.
"""

import argparse
import csv
import hashlib
import re
import sys
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10
    import tomli as tomllib

ROOT = Path(__file__).resolve().parents[1]
REGISTER = ROOT / "data/license-register.csv"
REQUIRED = {
    "api": ("provider", "model_id", "licence"),
    "self-hosted": ("source_url", "revision", "sha256", "licence", "licence_register"),
}
UNVERIFIED = "UNVERIFIED"
FLOATING = {"latest", "main", "master", "head"}
SHA256 = re.compile(r"[0-9a-f]{64}")


def check(entries: list[dict], lic_ids: set[str]) -> list[str]:
    errors = []
    for e in entries:
        if e.get("kind") != "model":
            continue  # prompts are in-repo text, not third-party artefacts
        eid, hosting = e.get("id", "?"), e.get("hosting")
        if hosting not in REQUIRED:
            errors.append(f"{eid}: hosting must be one of {sorted(REQUIRED)}")
            continue
        errors += [f"{eid}: missing {f}" for f in REQUIRED[hosting] if not e.get(f)]
        lic = e.get("licence_register")
        if lic and lic not in lic_ids:
            errors.append(f"{eid}: licence_register {lic} not in license register")
        if hosting == "api":
            continue
        sha, rev = e.get("sha256", ""), e.get("revision", "")
        if sha and sha != UNVERIFIED and not SHA256.fullmatch(sha):
            errors.append(f"{eid}: sha256 must be 64 lowercase hex or {UNVERIFIED}")
        if rev.lower() in FLOATING:
            errors.append(f"{eid}: revision {rev!r} is a floating alias; pin a tag or commit")
        if UNVERIFIED in (sha, rev) and e.get("status") != "not-deployed":
            errors.append(
                f"{eid}: unverified sha256/revision allowed only with status not-deployed"
            )
    return errors


def verify(entry: dict, path: Path) -> list[str]:
    want = entry.get("sha256", "")
    if not SHA256.fullmatch(want):
        return [f"{entry.get('id')}: no pinned sha256 to verify against ({want or 'missing'})"]
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    got = h.hexdigest()
    return [] if got == want else [f"{entry.get('id')}: sha256 mismatch, got {got}, want {want}"]


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("registry", type=Path)
    p.add_argument("--register", type=Path, default=REGISTER)
    p.add_argument("--verify", nargs=2, metavar=("ENTRY_ID", "FILE"))
    a = p.parse_args(argv)
    entries = tomllib.loads(a.registry.read_text(encoding="utf-8"))["entry"]
    with open(a.register, encoding="utf-8", newline="") as f:
        lic_ids = {row["lic_id"] for row in csv.DictReader(f)}
    errors = check(entries, lic_ids)
    if a.verify:
        eid, file = a.verify
        match = [e for e in entries if e.get("id") == eid]
        errors += verify(match[0], Path(file)) if match else [f"{eid}: not in registry"]
    for err in errors:
        print(f"FAIL {err}", file=sys.stderr)
    if not errors:
        print(f"OK {sum(e.get('kind') == 'model' for e in entries)} model entries checked")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
