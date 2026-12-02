"""DSR-SHRED: phi-service key shredder adapter and its fail-loud wiring. No Docker."""

import threading
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any
from uuid import UUID

import pytest
from medilens.modules.identity.infra.phi_key_shredder import (
    HttpPhiKeyShredder,
    NoopPhiKeyShredder,
    make_phi_key_shredder,
)
from medilens.modules.identity.infra.service_token import Verifier, bearer

SECRET = "test-secret"  # synthetic
PID = UUID("01890000-0000-7000-8000-000000000001")

Phi = tuple[str, list[tuple[str, dict[str, Any]]], dict[str, int]]


@pytest.fixture
def phi() -> Iterator[Phi]:
    """A stand-in phi-service that verifies the service token like the real one."""
    calls: list[tuple[str, dict[str, Any]]] = []
    status = {"code": 204}
    verifier = Verifier(SECRET, "phi-service")

    class Handler(BaseHTTPRequestHandler):
        def do_DELETE(self) -> None:  # noqa: N802
            calls.append((self.path, verifier.verify(bearer(self.headers["Authorization"]))))
            self.send_response(status["code"])
            self.end_headers()

        def log_message(self, *args: object) -> None:
            pass

    srv = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_port}", calls, status
    srv.shutdown()
    srv.server_close()


def test_http_shredder_deletes_profile_key_with_service_token(phi: Phi) -> None:
    url, calls, _ = phi
    HttpPhiKeyShredder(url + "/", SECRET).shred(PID)
    path, claims = calls[0]
    assert path == f"/v1/profiles/{PID}/key"
    assert claims["aud"] == "phi-service" and claims["iss"] == "api"
    assert claims["profiles"] == [str(PID)]


def test_http_shredder_raises_on_error_status(phi: Phi) -> None:
    url, _, status = phi
    status["code"] = 503
    with pytest.raises(OSError):
        HttpPhiKeyShredder(url, SECRET).shred(PID)


def test_missing_config_is_noop_only_locally() -> None:
    assert isinstance(make_phi_key_shredder("local", "", ""), NoopPhiKeyShredder)
    assert isinstance(make_phi_key_shredder("prod", "http://phi", "s"), HttpPhiKeyShredder)
    for env in ("dev", "staging", "prod"):
        with pytest.raises(RuntimeError, match="PHI_SERVICE"):
            make_phi_key_shredder(env, "http://phi", "")
