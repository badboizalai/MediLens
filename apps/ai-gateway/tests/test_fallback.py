import dataclasses
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest
from medilens_ai_gateway.config import load_config
from medilens_ai_gateway.fallback import FallbackSwitch
from medilens_ai_gateway.gateway import CompletionRequest, Gateway
from medilens_ai_gateway.providers import ProviderResult


@pytest.fixture
def agent():
    state = {"body": {"ai_fallback_provider": {"enabled": True, "provider": "bedrock"}}, "hits": 0}

    class H(BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802 (http.server API)
            state["hits"] += 1
            if state["body"] is None:
                self.send_response(500)
                self.end_headers()
                return
            self.send_response(200)
            self.end_headers()
            self.wfile.write(json.dumps(state["body"]).encode())

        def log_message(self, *a):
            pass

    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    state["url"] = f"http://127.0.0.1:{srv.server_port}/cfg"
    yield state
    srv.shutdown()


def test_enabled_flag_returns_provider_and_is_cached(agent):
    now = [0.0]
    sw = FallbackSwitch(agent["url"], clock=lambda: now[0])
    assert sw.provider() == "bedrock"
    assert sw.provider() == "bedrock"
    assert agent["hits"] == 1
    agent["body"]["ai_fallback_provider"]["enabled"] = False
    now[0] = 60
    assert sw.provider() is None
    assert agent["hits"] == 2


def test_unset_url_error_and_garbage_mean_no_fallback(agent):
    assert FallbackSwitch("").provider() is None
    agent["body"] = None
    assert FallbackSwitch(agent["url"]).provider() is None
    agent["body"] = {"other": 1}
    assert FallbackSwitch(agent["url"]).provider() is None
    assert FallbackSwitch("http://127.0.0.1:1/x").provider() is None


class Fixed:
    def __init__(self, name):
        self.name = name

    def complete(self, **kw):
        return ProviderResult(self.name, 1, 1)


def run(sw, allow=("anthropic", "bedrock")):
    cfg = dataclasses.replace(load_config(), provider_allowlist=frozenset(allow))
    gw = Gateway(cfg, Fixed("primary"), fallback=sw, fallback_providers={"bedrock": Fixed("fb")})
    return gw.complete(CompletionRequest("t", "p", "hello")).text


def test_gateway_routes_to_allowlisted_fallback(agent):
    assert run(FallbackSwitch(agent["url"])) == "fb"


def test_gateway_ignores_fallback_outside_allowlist_or_when_off(agent):
    assert run(FallbackSwitch(agent["url"]), allow=("anthropic",)) == "primary"
    agent["body"]["ai_fallback_provider"]["enabled"] = False
    assert run(FallbackSwitch(agent["url"])) == "primary"
    assert run(FallbackSwitch("")) == "primary"


def test_failing_agent_logs_once_per_cache_window_and_stays_none(caplog):
    now = [0.0]
    sw = FallbackSwitch("http://127.0.0.1:1/secret-path", clock=lambda: now[0])
    with caplog.at_level("WARNING", logger="medilens_ai_gateway.fallback"):
        assert sw.provider() is None
        assert sw.provider() is None
    assert len(caplog.records) == 1
    assert "secret-path" not in caplog.text
    assert "appconfig_fallback_fetch_failed" in caplog.text
