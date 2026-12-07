#!/usr/bin/env python3
"""Move the PHI schema from the app DB to `rds_phi`, then (separately) revoke its grants (ADR-0016).

Subcommands, each DRY-RUN BY DEFAULT (explicit --apply to write):
  copy    COPY every table of the PHI schema source -> target (target tables must already exist,
          created by phi-service migrations or `pg_dump --schema-only`, and must be EMPTY).
  verify  compare exact COUNT(*) per table; exit 1 on any difference.
  revoke  re-verify, and only if every count matches revoke the PHI role's grants on the source;
          --drop-schema additionally drops the (now redundant) schema from the source.

DSNs come only from PHI_SOURCE_DSN and PHI_TARGET_DSN; they are never printed. Only table names
and counts are logged, never row contents. COPY streams through this process (no temp files).
Note: the repo's api migrations create no `medilens_phi` role or phi schema in the app DB yet, so
schema and role are parameters; confirm them against the live app DB before the cutover.
"""

from __future__ import annotations

import argparse
import logging
import os
import sys

import psycopg
from psycopg import sql

log = logging.getLogger("phi_migration.db")

_TABLES = """
SELECT c.oid, c.relname FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
WHERE n.nspname = %s AND c.relkind IN ('r', 'p') AND NOT c.relispartition ORDER BY c.relname
"""
_FKS = "SELECT conrelid, confrelid FROM pg_constraint WHERE contype = 'f' AND conrelid <> confrelid"

Report = dict[str, "tuple[int, int | None]"]


def tables(conn: psycopg.Connection, schema: str) -> list[str]:
    """Tables of the schema, parents before children (FK order) so COPY satisfies constraints."""
    names = {oid: name for oid, name in conn.execute(_TABLES, (schema,)).fetchall()}
    deps: dict[int, set[int]] = {oid: set() for oid in names}
    for child, parent in conn.execute(_FKS).fetchall():
        if child in deps and parent in names:
            deps[child].add(parent)
    ordered: list[str] = []
    while deps:
        ready = sorted((o for o, d in deps.items() if not d), key=lambda o: names[o])
        if not ready:
            raise RuntimeError("foreign-key cycle in PHI schema; copy manually")
        for o in ready:
            ordered.append(names[o])
            del deps[o]
        for d in deps.values():
            d.difference_update(ready)
    return ordered


def count(conn: psycopg.Connection, schema: str, table: str) -> int:
    q = sql.SQL("SELECT count(*) FROM {}.{}").format(sql.Identifier(schema), sql.Identifier(table))
    row = conn.execute(q).fetchone()
    assert row is not None
    return int(row[0])


def compare(src: psycopg.Connection, dst: psycopg.Connection, schema: str) -> Report:
    """table -> (source count, target count or None if the table is missing on the target)."""
    on_target = set(tables(dst, schema))
    return {
        t: (count(src, schema, t), count(dst, schema, t) if t in on_target else None)
        for t in tables(src, schema)
    }


def mismatches(report: Report) -> list[str]:
    return [t for t, (s, d) in report.items() if s != d]


def copy_tables(
    src: psycopg.Connection, dst: psycopg.Connection, schema: str, *, apply: bool
) -> int:
    """Return the number of tables copied (or that would be). Refuses non-empty targets."""
    n = 0
    on_target = set(tables(dst, schema))
    for t in tables(src, schema):
        if t not in on_target:
            raise RuntimeError(f"target is missing table {schema}.{t}; create the schema first")
        if count(dst, schema, t):
            raise RuntimeError(f"target table {schema}.{t} is not empty; refusing to copy")
        ident = sql.SQL("{}.{}").format(sql.Identifier(schema), sql.Identifier(t))
        n += 1
        if not apply:
            log.info("would copy table=%s rows=%d", t, count(src, schema, t))
            continue
        with (
            src.cursor().copy(sql.SQL("COPY {} TO STDOUT (FORMAT binary)").format(ident)) as out,
            dst.cursor().copy(sql.SQL("COPY {} FROM STDIN (FORMAT binary)").format(ident)) as inp,
        ):
            for chunk in out:
                inp.write(chunk)
        log.info("copied table=%s", t)
    if apply:
        dst.commit()  # all tables or none: one transaction on the target
    return n


def revoke(
    src: psycopg.Connection,
    dst: psycopg.Connection,
    schema: str,
    role: str,
    *,
    apply: bool,
    drop_schema: bool,
) -> int:
    bad = mismatches(compare(src, dst, schema))
    if bad:
        log.error("row-count mismatch, grants NOT revoked: %s", ", ".join(bad))
        return 1
    s, r = sql.Identifier(schema), sql.Identifier(role)
    stmts = [
        sql.SQL("REVOKE ALL ON ALL TABLES IN SCHEMA {} FROM {}").format(s, r),
        sql.SQL("REVOKE ALL ON ALL SEQUENCES IN SCHEMA {} FROM {}").format(s, r),
        sql.SQL("REVOKE ALL ON SCHEMA {} FROM {}").format(s, r),
    ]
    if drop_schema:
        stmts.append(sql.SQL("DROP SCHEMA {} CASCADE").format(s))
    for st in stmts:
        log.info("%s %s", "run" if apply else "would run", st.as_string(src))
        if apply:
            src.execute(st)
    if apply:
        src.commit()
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("command", choices=["copy", "verify", "revoke"])
    ap.add_argument("--schema", default="phi", help="PHI schema name (default: phi)")
    ap.add_argument("--role", default="medilens_phi", help="role whose grants are revoked")
    ap.add_argument("--apply", action="store_true", help="write; default is a dry run")
    ap.add_argument("--drop-schema", action="store_true", help="revoke only: also DROP SCHEMA")
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        src_dsn, dst_dsn = os.environ["PHI_SOURCE_DSN"], os.environ["PHI_TARGET_DSN"]
    except KeyError as exc:
        log.error("environment variable %s is required", exc.args[0])
        return 2
    if src_dsn == dst_dsn:
        log.error("source and target DSN are identical")
        return 2
    try:
        with psycopg.connect(src_dsn) as src, psycopg.connect(dst_dsn) as dst:
            if args.command == "copy":
                n = copy_tables(src, dst, args.schema, apply=args.apply)
                log.info("%s tables=%d", "APPLY" if args.apply else "DRY-RUN", n)
                return 0
            if args.command == "revoke":
                return revoke(
                    src, dst, args.schema, args.role, apply=args.apply, drop_schema=args.drop_schema
                )
            report = compare(src, dst, args.schema)
            for t, (s, d) in report.items():
                log.info("table=%s source=%d target=%s", t, s, d)
            bad = mismatches(report)
            log.info("verify %s", f"FAILED: {', '.join(bad)}" if bad else "OK")
            return 1 if bad else 0
    except RuntimeError as exc:  # our own messages: table names only
        log.error("failed: %s", exc)
        return 1
    except psycopg.Error as exc:
        log.error("failed: %s", type(exc).__name__)  # driver message may echo row data
        return 1


if __name__ == "__main__":
    sys.exit(main())
