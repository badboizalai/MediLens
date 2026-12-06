"""Reuse the Testcontainers Postgres and Alembic fixtures of tests/db."""

import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    "db_conftest", Path(__file__).parents[1] / "db" / "conftest.py"
)
_mod = importlib.util.module_from_spec(_spec)  # type: ignore[arg-type]
_spec.loader.exec_module(_mod)  # type: ignore[union-attr]
pg_url, alembic_cfg = _mod.pg_url, _mod.alembic_cfg
