"""DB perf check (R13-06): real repository SQL, EXPLAIN (ANALYZE, BUFFERS), synthetic volume.

Skipped unless MEDILENS_DB_PERF=1 (needs Docker; ~1 min). Seeds ~10k documents, 100k findings and
500 profiles at the pre-index revision, records plans, upgrades to head and records them again on
the same data. The report is printed and, if MEDILENS_DB_PERF_OUT is set, written there as JSON.
Timings are local measurements, not a benchmark.
"""

import json
import os
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from alembic import command
from medilens.modules.clinical.infra.fhir_export_repository import SqlFhirExportRepository
from medilens.modules.clinical.infra.sql_repository import SqlClinicalRepository
from medilens.modules.document.infra.dsr import SqlDocumentDsr
from medilens.modules.document.infra.sql_repository import SqlDocumentRepository
from medilens.modules.extraction.infra.sql_repository import SqlReviewRepository
from medilens.modules.sharing.infra.sql_repository import SqlShareRepository
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import Session

pytestmark = pytest.mark.skipif(
    os.environ.get("MEDILENS_DB_PERF") != "1", reason="set MEDILENS_DB_PERF=1 to run"
)

BEFORE_REV = os.environ.get("MEDILENS_DB_PERF_BEFORE", "0017")
PROFILES, DOCS, CONDS_PER_DOC, OBS_PER_DOC, FIELDS_PER_DOC = 500, 10_000, 10, 5, 5
HEAVY, IDLE = 20_000, 50_000

_SEED = f"""
INSERT INTO identity.users (external_sub)
  SELECT 'perf-user-' || g FROM generate_series(1, {PROFILES}) g;
INSERT INTO identity.patient_profiles (owner_user_id, birth_year)
  SELECT id, 1950 + (row_number() OVER ())::int % 50 FROM identity.users;
CREATE TEMP TABLE p AS SELECT (row_number() OVER (ORDER BY id))::int - 1 AS rn, id
  FROM identity.patient_profiles;
-- idle accounts: a realistic user base is far larger than the set that has uploaded records
INSERT INTO identity.users (external_sub) SELECT 'idle-' || g FROM generate_series(1, {IDLE}) g;
INSERT INTO identity.patient_profiles (owner_user_id)
  SELECT id FROM identity.users WHERE external_sub LIKE 'idle-%';
INSERT INTO clinical.documents (profile_id, storage_key, sha256, mime, status, pages)
  SELECT p.id, 'perf/' || g, md5(g::text), 'application/pdf',
         (ARRAY['uploaded','pending','processing','ready','confirmed'])[1 + g % 5], 2
  FROM generate_series(1, {DOCS}) g JOIN p ON p.rn = g % {PROFILES};
INSERT INTO clinical.extraction_runs (profile_id, document_id, status, raw_output)
  SELECT profile_id, id, 'confirmed', '{{"findings": []}}'::jsonb FROM clinical.documents;
INSERT INTO clinical.extraction_fields (profile_id, run_id, field_path, value)
  SELECT r.profile_id, r.id, 'f' || g, 'v' FROM clinical.extraction_runs r,
  generate_series(1, {FIELDS_PER_DOC}) g;
INSERT INTO clinical.encounters (profile_id, date, source_run_id)
  SELECT profile_id, current_date - (row_number() OVER ())::int % 900, id
  FROM clinical.extraction_runs;
INSERT INTO clinical.conditions (profile_id, encounter_id, unit_code, status, severity, label,
                                 source_run_id)
  SELECT e.profile_id, e.id, 'general', 'active', (ARRAY['mild','moderate','severe'])[1 + g % 3],
         'synthetic ' || g, e.source_run_id
  FROM clinical.encounters e, generate_series(1, {CONDS_PER_DOC}) g;
INSERT INTO clinical.body_findings (profile_id, condition_id, region_code, severity, observed_at)
  SELECT profile_id, id, 'region.' || (row_number() OVER ()) % 60, severity,
         now() - ((row_number() OVER ()) % 900 || ' days')::interval
  FROM clinical.conditions;
INSERT INTO clinical.observations (profile_id, loinc_code, name, value, observed_at, source_run_id)
  SELECT r.profile_id, 'L' || g, 'obs ' || g, '1', now(), r.id FROM clinical.extraction_runs r,
  generate_series(1, {OBS_PER_DOC}) g;
INSERT INTO clinical.share_grants (profile_id, grantee_user_id, scope, expires_at)
  SELECT p.id, u.id, 'read', now() + interval '30 days' FROM p
  JOIN identity.users u ON u.external_sub = 'perf-user-' || ((p.rn + 1) % {PROFILES} + 1);
-- one heavy profile (the first one): +{HEAVY} conditions, findings and observations
INSERT INTO clinical.conditions (profile_id, unit_code, status, severity, label)
  SELECT p.id, 'general', 'active', 'mild', 'heavy ' || g
  FROM p, generate_series(1, {HEAVY}) g WHERE p.rn = 0;
INSERT INTO clinical.body_findings (profile_id, condition_id, region_code, severity, observed_at)
  SELECT profile_id, id, 'region.' || (row_number() OVER ()) % 60, 'mild',
         now() - ((row_number() OVER ()) % 900 || ' days')::interval
  FROM clinical.conditions WHERE label LIKE 'heavy %';
INSERT INTO clinical.observations (profile_id, name, value, observed_at)
  SELECT p.id, 'heavy ' || g, '1', now() FROM p, generate_series(1, {HEAVY}) g WHERE p.rn = 0;
ANALYZE
"""


class _NoStorage:
    def presign_original(self, *_a: Any) -> str:
        return ""


def _nodes(plan: dict[str, Any], acc: list[str]) -> list[str]:
    if "Scan" in plan["Node Type"] or plan["Node Type"] == "Sort":
        acc.append(f"{plan['Node Type']} {plan.get('Relation Name', '')}".strip())
    for child in plan.get("Plans", []):
        _nodes(child, acc)
    return acc


def _collect(url: str, heavy: bool) -> dict[str, dict[str, Any]]:
    """Run each repository call once, capture the SQL it issues, EXPLAIN ANALYZE it as app_rw."""
    engine = create_engine(url)
    with engine.connect() as c:
        order = "count(*) DESC" if heavy else "count(*)"  # most / fewest conditions
        profile, sub = c.execute(
            text(
                "SELECT p.id, u.external_sub FROM clinical.conditions c"
                " JOIN identity.patient_profiles p ON p.id = c.profile_id"
                " JOIN identity.users u ON u.id = p.owner_user_id"
                f" GROUP BY p.id, u.external_sub ORDER BY {order} LIMIT 1"
            )
        ).one()
        doc, run = c.execute(
            text(
                "SELECT d.id, r.id FROM clinical.documents d JOIN clinical.extraction_runs r"
                " ON r.document_id = d.id WHERE d.profile_id = :p LIMIT 1"
            ),
            {"p": profile},
        ).one()
    calls: dict[str, Callable[[Session], Any]] = {
        "resolve + findings timeline": lambda s: (
            SqlClinicalRepository(s).resolve(sub),
            SqlClinicalRepository(s).findings(profile, None, 50),
        ),
        "observations": lambda s: SqlClinicalRepository(s).observations(profile, 50),
        "ct reports": lambda s: SqlClinicalRepository(s).ct_reports(profile, None),
        "mesh regions": lambda s: SqlClinicalRepository(s).mesh_regions(profile, doc),
        "reproject (clear run)": lambda s: SqlClinicalRepository(s)._clear(run),
        "fhir export conditions": lambda s: SqlFhirExportRepository(s).conditions(profile),
        "shared findings": lambda s: SqlShareRepository(s).findings(profile, None, 50),
        "document status poll": lambda s: SqlDocumentRepository(s).get(doc),
        "pending count": lambda s: SqlDocumentRepository(s).count_pending(),
        "duplicate check": lambda s: SqlDocumentRepository(s).has_duplicate(profile, "x", doc),
        "document export (dsr)": lambda s: SqlDocumentDsr(s, _NoStorage()).export_profile(profile),  # type: ignore[arg-type]
        "review latest run": lambda s: SqlReviewRepository(s).latest_run(doc),
        "review fields": lambda s: SqlReviewRepository(s).fields(run),
    }
    out: dict[str, dict[str, Any]] = {}
    for name, call in calls.items():
        captured: list[tuple[str, Any]] = []

        def grab(_c: Any, _cur: Any, stmt: str, params: Any, *_a: Any, captured=captured) -> None:
            if re.match(r"\s*(SELECT|UPDATE|DELETE)", stmt, re.I) and "set_config" not in stmt:
                captured.append((stmt, params))

        with Session(engine) as s:
            s.execute(text("SET LOCAL ROLE app_rw"))  # RLS applies; the superuser would bypass it
            s.execute(text("SELECT set_config('app.profile_ids', :i, true)"), {"i": str(profile)})
            event.listen(engine, "before_cursor_execute", grab)
            try:
                call(s)
            finally:
                event.remove(engine, "before_cursor_execute", grab)
            plans = []
            for stmt, params in captured:
                cur = s.connection().connection.cursor()  # the exact captured SQL text
                cur.execute("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + stmt, params)
                plan = cur.fetchone()[0][0]
                plans.append(
                    {
                        "ms": round(plan["Execution Time"], 2),
                        "nodes": _nodes(plan["Plan"], []),
                        "sql": " ".join(stmt.split())[:200],
                    }
                )
            s.rollback()  # the _clear UPDATE under EXPLAIN ANALYZE really runs: never persist
        out[name] = {"ms": round(sum(p["ms"] for p in plans), 2), "plans": plans}
    return out


def test_db_perf(pg_url: str, alembic_cfg: Any) -> None:
    command.upgrade(alembic_cfg, BEFORE_REV)
    eng = create_engine(pg_url)
    with eng.begin() as c:
        for stmt in _SEED.split(";\n"):
            c.execute(text(stmt))
    with eng.connect() as c:
        rows = {
            t: c.execute(text(f"SELECT count(*) FROM clinical.{t}")).scalar()
            for t in ("documents", "body_findings", "conditions", "extraction_fields")
        }
    before = _collect(pg_url, False) | {f"heavy: {k}": v for k, v in _collect(pg_url, True).items()}
    command.upgrade(alembic_cfg, "head")
    with eng.begin() as c:
        c.execute(text("ANALYZE"))
    after = _collect(pg_url, False) | {f"heavy: {k}": v for k, v in _collect(pg_url, True).items()}
    command.downgrade(alembic_cfg, "-1")  # reversible: upgrade, downgrade -1, upgrade
    command.upgrade(alembic_cfg, "head")
    for name in before:
        print(f"{name}: {before[name]['ms']} ms -> {after[name]['ms']} ms")
    if out := os.environ.get("MEDILENS_DB_PERF_OUT"):
        Path(out).write_text(
            json.dumps({"rows": rows, "before": before, "after": after}, indent=1, default=str)
        )
    # after the migration no profile-scoped query may sequentially scan a large table
    big = {"body_findings", "conditions", "extraction_fields", "extraction_runs", "documents"}
    for name, r in after.items():
        for p in r["plans"]:
            seq = [n for n in p["nodes"] if n.startswith("Seq Scan") and n.split()[-1] in big]
            assert not seq or name == "pending count", f"{name}: {seq}"
