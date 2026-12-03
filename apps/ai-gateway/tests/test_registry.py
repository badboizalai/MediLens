from pathlib import Path

from medilens_ai_gateway.config import load_config, tomllib

ROOT = Path(__file__).resolve().parents[3]
ENTRIES = tomllib.loads((ROOT / "ml/registry/models.toml").read_text())["entry"]
STATUS = {"shadow", "canary", "active", "retired"}


def test_entries_are_complete_with_existing_cards():
    ids = [e["id"] for e in ENTRIES]
    assert len(ids) == len(set(ids))
    for e in ENTRIES:
        assert {"id", "kind", "provider", "purpose", "status", "card", "owner"} <= e.keys()
        assert e["kind"] in {"model", "prompt"} and e["status"] in STATUS
        assert (ROOT / e["card"]).is_file(), e["card"]


def test_allowlist_matches_non_retired_models():
    live = {e["id"] for e in ENTRIES if e["kind"] == "model" and e["status"] != "retired"}
    assert live == set(load_config().allowlist)
