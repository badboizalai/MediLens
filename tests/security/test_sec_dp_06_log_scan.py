"""SEC-DP-06 repo-wide log scan: no logging call in any service can carry PHI/PII.

Static (AST over apps/*/src). Rules: no tracebacks (exception text can hold row values), and no
argument may name a PHI-bearing variable or pass an exception object. Counts, ids, enum labels and
`type(exc).__name__` are fine.
"""

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LEVELS = {"debug", "info", "warning", "warn", "error", "exception", "critical"}
LOGGERS = {"log", "logger", "logging", "_log", "LOG"}
PHI_NAMES = {
    "name", "full_name", "patient_name", "email", "phone", "address", "dob", "national_id",
    "text", "ocr_text", "raw_text", "page_text", "pages_text", "content", "body", "payload",
    "prompt", "response", "diagnosis", "finding", "findings", "medication", "password", "token",
    "secret",
    "exc", "e", "err", "ex", "exception",  # an exception object stringifies its message
}  # fmt: skip


def _is_log_call(node: ast.AST) -> bool:
    f = getattr(node, "func", None)
    return (
        isinstance(node, ast.Call)
        and isinstance(f, ast.Attribute)
        and f.attr in LEVELS
        and isinstance(f.value, ast.Name)
        and f.value.id in LOGGERS
    )


def _log_calls() -> list[tuple[str, ast.Call]]:
    return [
        (f"{p.relative_to(ROOT)}:{n.lineno}", n)
        for p in sorted(ROOT.glob("apps/*/src/**/*.py"))
        for n in ast.walk(ast.parse(p.read_text()))
        if _is_log_call(n)
    ]


def _names(node: ast.AST) -> set[str]:
    """Names under node, ignoring anything wrapped in type(...) or len(...)."""
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        if node.func.id in {"type", "len"}:
            return set()
    found = set()
    if isinstance(node, ast.Name):
        found.add(node.id)
    elif isinstance(node, ast.Attribute):
        found.add(node.attr)
        if isinstance(node.value, ast.Name):  # `e.reason` names the field, not the object
            return found
    for child in ast.iter_child_nodes(node):
        found |= _names(child)
    return found


def _phi_hits(call: ast.Call) -> set[str]:
    names: set[str] = set()
    for a in call.args:
        names |= _names(a)
    for k in call.keywords:
        names |= _names(k.value) | ({k.arg} if k.arg else set())
    return {n for n in names if n.lower() in PHI_NAMES}


def _writes_traceback(call: ast.Call) -> bool:
    if call.func.attr == "exception":
        return True
    return any(
        k.arg == "exc_info" and not (isinstance(k.value, ast.Constant) and k.value.value is False)
        for k in call.keywords
    )


def test_the_scan_sees_every_service_and_finds_log_calls():
    sites = [s for s, _ in _log_calls()]
    for app in ("api", "worker", "phi-service", "ai-gateway"):
        assert any(s.startswith(f"apps/{app}/") for s in sites), app


def test_no_log_call_writes_a_traceback():
    bad = [s for s, c in _log_calls() if _writes_traceback(c)]
    assert not bad, f"tracebacks carry exception text (may hold PHI): {bad}"


def test_no_log_call_passes_a_phi_bearing_value():
    bad = {s: sorted(h) for s, c in _log_calls() if (h := _phi_hits(c))}
    assert not bad, bad


def test_no_trace_or_error_tracking_sdk_is_wired_in():
    """Traces and error tracking would bypass the log scrubber; add one only with its own PHI test."""
    sdks = {
        "sentry_sdk",
        "opentelemetry",
        "ddtrace",
        "newrelic",
        "rollbar",
        "bugsnag",
        "elasticapm",
    }
    seen: set[str] = set()
    for p in ROOT.glob("apps/*/src/**/*.py"):
        for n in ast.walk(ast.parse(p.read_text())):
            if isinstance(n, ast.Import):
                seen |= {a.name.split(".")[0] for a in n.names}
            elif isinstance(n, ast.ImportFrom) and n.module:
                seen.add(n.module.split(".")[0])
    assert not seen & sdks, seen & sdks


def test_scanner_flags_known_bad_patterns():
    """Self-check so the scan cannot go green by matching nothing."""
    src = 'log.info("x", text=t)\nlog.error("x %s", e)\nlog.exception("x")\nlog.info("ok", n=len(pages))'
    calls = [n for n in ast.walk(ast.parse(src)) if _is_log_call(n)]
    calls.sort(key=lambda n: n.lineno)
    assert [bool(_phi_hits(c)) or _writes_traceback(c) for c in calls] == [True, True, True, False]
