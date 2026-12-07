from collections.abc import Iterator
from datetime import datetime, timedelta, timezone

import psycopg
import pytest

from tests.marts.test_metrics_mart import _dsn, run

# Monday, long past so every window has closed.
W0 = datetime(2026, 1, 5, tzinfo=timezone.utc)


@pytest.fixture
def dash(migrated_url: str) -> Iterator[psycopg.Connection]:
    with psycopg.connect(_dsn(migrated_url), autocommit=True) as c:
        for f in ("01_schema.sql", "03_product_dashboard.sql"):
            c.execute((run.HERE / "sql" / f).read_text())
        yield c
        c.execute("DROP SCHEMA IF EXISTS analytics CASCADE")


def _ev(c: psycopg.Connection, who: str, event: str, at: datetime, confirmed: bool | None = None):
    c.execute(
        "INSERT INTO analytics.product_events VALUES (%s, %s, %s, %s)", (who, event, at, confirmed)
    )


def test_activation_north_star_retention(dash: psycopg.Connection) -> None:
    d = timedelta
    for i in range(6):  # 6 signups in W0
        who = f"u{i}"
        _ev(dash, who, "profile.created", W0 + d(hours=i))
    for i in range(3):  # u0-u2 activate: upload + confirm inside 7 days
        _ev(dash, f"u{i}", "document.uploaded", W0 + d(days=1))
        _ev(dash, f"u{i}", "document.confirmed", W0 + d(days=2))
    _ev(dash, "u3", "document.uploaded", W0 + d(days=1))  # upload only
    _ev(dash, "u4", "document.uploaded", W0 + d(days=1))  # confirms too late
    _ev(dash, "u4", "document.confirmed", W0 + d(days=9))
    for i in range(6):  # W1 returners u0-u4 view confirmed; u5 views unconfirmed
        _ev(dash, f"u{i}", "viewer.opened", W0 + d(days=8), confirmed=i < 5)
    for i in range(2):  # W4: two viewers only (below k)
        _ev(dash, f"u{i}", "viewer.opened", W0 + d(days=29), confirmed=True)
    _ev(dash, "u0", "viewer.opened", W0 + d(days=9), confirmed=True)

    assert dash.execute(
        "SELECT cohort_week, signed_up, activated, activation_rate "
        "FROM analytics.v_activation_weekly"
    ).fetchall() == [(W0.date(), 6, None, None)]  # numerator 3 < 5: suppressed
    ns = dash.execute(
        "SELECT week, confirmed_views, viewing_profiles FROM analytics.v_north_star_weekly"
    ).fetchall()
    assert ns == [(W0.date() + d(days=7), 6, 5)]  # W4 week has 2 profiles: suppressed
    rt = dash.execute(
        "SELECT week_offset, cohort_size, retained, retention_rate "
        "FROM analytics.v_retention_weekly ORDER BY 1"
    ).fetchall()
    assert rt == [(1, 6, 6, 1.0), (4, 6, None, None)]  # retained 2 < 5: suppressed
