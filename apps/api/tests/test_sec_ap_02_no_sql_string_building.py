"""SEC-AP-02: SQL is parameterised. No f-string, `%`, `+` or `.format` feeds text()/execute().

AST scan of every app source tree (Semgrep has no dedicated SQL-concat rule yet). Fails if a query is built
from a non-constant string; use bound parameters instead. Alembic migrations are out of scope: they
are DDL run by the owner role, never with request data.
"""

import ast
from pathlib import Path

APPS = Path(__file__).resolve().parents[2]  # apps/: api, worker, phi-service, ai-gateway
SINKS = {"text", "execute", "exec_driver_sql"}


def _is_built(node: ast.expr) -> bool:
    if isinstance(node, ast.JoinedStr):  # f-string; a constant-only f-string has no placeholder
        return any(isinstance(v, ast.FormattedValue) for v in node.values)
    if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Mod)):
        return not (_const(node.left) and _const(node.right))
    return (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "format"
    )


def _const(node: ast.expr) -> bool:
    return isinstance(node, ast.Constant) or (
        isinstance(node, ast.BinOp) and _const(node.left) and _const(node.right)
    )


def _offenders(source: str, name: str = "<mem>") -> list[str]:
    out = []
    for n in ast.walk(ast.parse(source, name)):
        if not (isinstance(n, ast.Call) and n.args):
            continue
        f = n.func
        sink = f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else ""
        if sink in SINKS and _is_built(n.args[0]):
            out.append(f"{name}:{n.lineno}")
    return out


def test_sec_ap_02_scanner_catches_the_unsafe_shapes() -> None:
    bad = [
        'session.execute(text(f"SELECT * FROM t WHERE id = {x}"))',
        'session.execute(text("SELECT * FROM t WHERE id = " + x))',
        'session.execute(text("SELECT %s" % x))',
        'conn.exec_driver_sql("SELECT {}".format(x))',
    ]
    for src in bad:
        assert _offenders(src), src
    assert not _offenders('session.execute(text("SELECT 1 WHERE id = :i"), {"i": x})')


def test_sec_ap_02_no_dynamic_sql_in_app_source() -> None:
    files = sorted(APPS.glob("*/src/**/*.py"))
    assert len(files) > 50
    found = [o for f in files for o in _offenders(f.read_text(), str(f.relative_to(APPS)))]
    assert found == [], f"SQL built from non-constant strings: {found}"
