"""Tests for tools/model_supply_chain.py (synthetic registry entries only)."""

import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import model_supply_chain as m  # noqa: E402

LICS = {"LIC-015"}
SHA = "a" * 64


def weights(**kw):
    e = {
        "id": "seg-weights",
        "kind": "model",
        "hosting": "self-hosted",
        "status": "active",
        "source_url": "https://example.org/weights",
        "revision": "v2.4.0",
        "sha256": SHA,
        "licence": "Apache-2.0",
        "licence_register": "LIC-015",
    }
    return {**e, **kw}


def api(**kw):
    e = {
        "id": "llm",
        "kind": "model",
        "hosting": "api",
        "status": "active",
        "provider": "bedrock",
        "model_id": "vendor.model-1",
        "licence": "LicenseRef-Vendor-Terms",
    }
    return {**e, **kw}


def test_good_entries_pass():
    assert m.check([weights(), api(), {"id": "p", "kind": "prompt"}], LICS) == []


def test_missing_fields_fail():
    e = weights()
    del e["revision"]
    assert any("revision" in x for x in m.check([e], LICS))
    a = api()
    del a["model_id"]
    assert any("model_id" in x for x in m.check([a], LICS))
    assert any("hosting" in x for x in m.check([{"id": "x", "kind": "model"}], LICS))


def test_unverified_self_hosted_fails_unless_not_deployed():
    assert m.check([weights(sha256="UNVERIFIED")], LICS)
    assert m.check([weights(sha256="UNVERIFIED", status="not-deployed")], LICS) == []


def test_bad_hash_and_floating_revision_fail():
    assert m.check([weights(sha256="abc")], LICS)
    assert m.check([weights(revision="main")], LICS)


def test_licence_not_in_register_fails():
    assert any("LIC-999" in x for x in m.check([weights(licence_register="LIC-999")], LICS))
    assert m.check([api(licence_register="LIC-999")], LICS)


def test_verify_hash(tmp_path):
    f = tmp_path / "w.bin"
    f.write_bytes(b"tiny synthetic weights")
    good = hashlib.sha256(f.read_bytes()).hexdigest()
    assert m.verify(weights(sha256=good), f) == []
    assert m.verify(weights(), f)  # mismatch
    assert m.verify(weights(sha256="UNVERIFIED"), f)


def test_real_registry_passes():
    assert m.main([str(m.ROOT / "ml/registry/models.toml")]) == 0
