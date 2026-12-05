#!/usr/bin/env python3
"""Per-route first-load JS and largest chunks from a Next.js build (stdlib only).

Usage: python3 tools/web/bundle_size.py [--next-dir apps/web/.next] [--json]
       [--max-first-load-kb N]   exit 1 if any route's gzip first-load JS > N KB.
       [--max-lazy-kb N]         exit 1 if any lazy chunk is > N KB gzip, except chunks
       [--lazy-allow GLOB=KB]    matching GLOB (repeatable), whose gzip sum must be <= KB.
Budgets: docs/architecture/adr/0008-bundle-size-budget.md (make bundle-check).

First load of a route = union of JS files listed in .next/app-build-manifest.json for
its page plus every ancestor layout (CSS excluded), like Next's own "First Load JS".
Sizes: raw bytes and gzip level 9. KB = 1000 bytes (as Next prints). Lazy chunks =
files in static/chunks not referenced by any route entry nor Next runtime
(framework/main/polyfills): i.e. loaded on demand via dynamic import().
"""

import argparse
import gzip
import json
import sys
from fnmatch import fnmatch
from pathlib import Path

# Loaded by Next itself, not via route manifests nor dynamic import().
RUNTIME = ("framework-", "main-", "polyfills-", "webpack-")


def _size(root: Path, rel: str, cache: dict) -> tuple[int, int]:
    if rel not in cache:
        data = (root / rel).read_bytes()
        cache[rel] = (len(data), len(gzip.compress(data, 9)))
    return cache[rel]


def _totals(root: Path, files: set[str], cache: dict) -> dict:
    sizes = [_size(root, f, cache) for f in files]
    return {"raw": sum(s[0] for s in sizes), "gzip": sum(s[1] for s in sizes)}


def measure(next_dir: Path) -> dict:
    pages = json.loads((next_dir / "app-build-manifest.json").read_text())["pages"]
    js = {k: {f for f in v if f.endswith(".js")} for k, v in pages.items()}
    cache: dict = {}
    routes = {}
    for key, files in js.items():
        if not key.endswith("/page"):
            continue
        segs = key.removesuffix("/page").split("/")[1:]
        layouts = ["/layout"] + [
            "/" + "/".join(segs[: i + 1]) + "/layout" for i in range(len(segs))
        ]
        used = set(files).union(*(js.get(lay, set()) for lay in layouts))
        routes[key.removesuffix("/page") or "/"] = _totals(next_dir, used, cache) | {
            "files": len(used)
        }
    referenced = set().union(*js.values()) if js else set()
    chunks = []
    for p in sorted((next_dir / "static" / "chunks").rglob("*.js")):
        rel = p.relative_to(next_dir).as_posix()
        raw, gz = _size(next_dir, rel, cache)
        chunks.append(
            {
                "file": rel,
                "raw": raw,
                "gzip": gz,
                "lazy": rel not in referenced and not rel.split("/")[-1].startswith(RUNTIME),
            }
        )
    chunks.sort(key=lambda c: c["raw"], reverse=True)
    return {"routes": routes, "chunks": chunks}


def render(res: dict, top: int = 10) -> str:
    def kb(n: int) -> str:
        return f"{n / 1000:.1f}"

    out = [f"{'route':50} {'raw KB':>8} {'gzip KB':>8}"]
    for r, t in sorted(res["routes"].items(), key=lambda x: -x[1]["gzip"]):
        out.append(f"{r:50} {kb(t['raw']):>8} {kb(t['gzip']):>8}")
    out += ["", f"largest chunks (top {top}):"]
    for c in res["chunks"][:top]:
        tag = "lazy" if c["lazy"] else "eager"
        out.append(f"{c['file']:50} {kb(c['raw']):>8} {kb(c['gzip']):>8} {tag}")
    return "\n".join(out)


def _allow(arg: str) -> tuple[str, float]:
    glob, sep, kb = arg.rpartition("=")
    if not sep or not glob:
        raise argparse.ArgumentTypeError(f"expected GLOB=KB, got {arg!r}")
    return glob, float(kb)


def check(
    res: dict, max_first_load_kb: float | None, max_lazy_kb: float | None, allow: list
) -> list[str]:
    """Budget violations (empty list = pass). KB = 1000 bytes gzip."""
    fails = []
    if max_first_load_kb is not None:
        over = [r for r, t in res["routes"].items() if t["gzip"] > max_first_load_kb * 1000]
        if over:
            fails.append(f"first-load over {max_first_load_kb} KB gzip: {', '.join(over)}")
    lazy = [c for c in res["chunks"] if c["lazy"]]
    for glob, kb in allow:
        total = sum(c["gzip"] for c in lazy if fnmatch(c["file"], glob))
        if total > kb * 1000:
            fails.append(f"lazy group {glob} is {total / 1000:.1f} KB gzip, budget {kb} KB")
    if max_lazy_kb is not None:
        over = [
            f"{c['file']} ({c['gzip'] / 1000:.1f})"
            for c in lazy
            if c["gzip"] > max_lazy_kb * 1000 and not any(fnmatch(c["file"], g) for g, _ in allow)
        ]
        if over:
            fails.append(f"lazy chunk over {max_lazy_kb} KB gzip: {', '.join(over)}")
    return fails


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--next-dir", type=Path, default=Path("apps/web/.next"))
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--max-first-load-kb", type=float)
    ap.add_argument("--max-lazy-kb", type=float)
    ap.add_argument("--lazy-allow", type=_allow, action="append", default=[], metavar="GLOB=KB")
    args = ap.parse_args(argv)
    if not (args.next_dir / "app-build-manifest.json").exists():
        print(
            f"no build at {args.next_dir}; run pnpm --filter @medilens/web build", file=sys.stderr
        )
        return 2
    res = measure(args.next_dir)
    print(json.dumps(res, indent=2) if args.json else render(res))
    fails = check(res, args.max_first_load_kb, args.max_lazy_kb, args.lazy_allow)
    for f in fails:
        print(f"FAIL: {f}", file=sys.stderr)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
