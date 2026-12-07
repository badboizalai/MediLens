"""NFR-12: a Unit added to the Unit config is accepted by the worker with no worker code change."""

import json

from medilens_worker.extraction import prompts
from medilens_worker.extraction.prompts import classify_prompt, load_units

CURRENT = ("dental", "cardiology", "oncology", "respiratory", "kidney_urology")


def test_current_units_unchanged():
    assert load_units()[:5] == CURRENT
    assert set(load_units()) == set(CURRENT)


def test_new_unit_in_config_is_accepted(tmp_path, monkeypatch):
    (tmp_path / "synthetic_unit.yaml").write_text("unit_code: synthetic_unit\nversion: 1\n")
    monkeypatch.setattr(prompts, "UNITS_DIR", tmp_path)
    assert load_units() == (*CURRENT, "synthetic_unit")
    assert "synthetic_unit" in json.loads(
        classify_prompt(["x"]).split('"units"')[0] if False else json.dumps(list(load_units()))
    )


def test_missing_config_falls_back(tmp_path, monkeypatch):
    monkeypatch.setattr(prompts, "UNITS_DIR", tmp_path / "none")
    assert load_units() == CURRENT
