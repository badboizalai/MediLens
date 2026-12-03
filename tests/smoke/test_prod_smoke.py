"""prod_smoke.py against a local stub server (pass and fail cases)."""

import importlib.util
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location(
    "prod_smoke", Path(__file__).with_name("prod_smoke.py")
)
smoke = importlib.util.module_from_spec(spec)
spec.loader.exec_module(smoke)

SEC = {
    "Content-Security-Policy": "default-src 'self'",
    "Strict-Transport-Security": "max-age=1",
    "X-Content-Type-Options": "nosniff",
}


def make_handler(*, headers=True, openapi=404):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def reply(self, code, body=b"", ctype="text/plain", extra=None):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            for k, v in (extra or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):  # noqa: N802 - http.server API
            p = self.path
            if p in ("/healthz", "/readyz"):
                self.reply(200, b"{}")
            elif p == "/":
                self.reply(200, b"<html>", "text/html", SEC if headers else {})
            elif p == "/.well-known/security.txt":
                self.reply(200, b"Contact: mailto:security@example.invalid\n")
            elif p == "/openapi.json":
                self.reply(openapi, b"{}")
            elif p.startswith("/v1/"):
                self.reply(401, json.dumps({"status": 401}).encode(), "application/problem+json")
            else:
                self.reply(404)

    return H


@pytest.fixture
def serve():
    servers = []

    def start(**kw):
        s = HTTPServer(("127.0.0.1", 0), make_handler(**kw))
        threading.Thread(target=s.serve_forever, daemon=True).start()
        servers.append(s)
        return f"http://127.0.0.1:{s.server_port}"

    yield start
    for s in servers:
        s.shutdown()
        s.server_close()


def test_all_pass(serve, capsys):
    assert smoke.main(["--base-url", serve()]) == 0
    assert "FAIL" not in capsys.readouterr().out


def test_missing_headers_and_exposed_openapi_fail(serve, capsys):
    assert smoke.main(["--base-url", serve(headers=False, openapi=200)]) == 1
    out = capsys.readouterr().out
    assert "FAIL web / 200 + security headers: missing headers" in out
    assert "FAIL api openapi not exposed" in out


def test_unreachable_fails(capsys):
    assert smoke.main(["--base-url", "http://127.0.0.1:1"]) == 1
    assert "FAIL" in capsys.readouterr().out


def test_refuses_without_base_url():
    with pytest.raises(SystemExit) as e:
        smoke.main([])
    assert e.value.code == 2


def test_token_never_printed(serve, monkeypatch, capsys):
    monkeypatch.setenv("MEDILENS_SMOKE_TOKEN", "s3cret-token")
    smoke.main(["--base-url", serve()])
    out = capsys.readouterr().out
    assert "s3cret-token" not in out
    assert "api token accepted" in out
