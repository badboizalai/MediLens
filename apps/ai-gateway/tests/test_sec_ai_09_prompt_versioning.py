"""SEC-AI-09: model/prompt versions are stored, and a prompt change is a new version via PR + eval.

A released prompt directory is immutable: its content hash is pinned below. Editing prompt text in
place fails here; the change must be a new `ml/prompts/<name>-vN` directory, a new registry entry
(+ Model Card), a new pin, and a worker `PROMPT_VERSION` bump, all in a PR that triggers the eval.
"""

import hashlib
import re
from pathlib import Path

from medilens_ai_gateway.config import tomllib

ROOT = Path(__file__).resolve().parents[3]
PROMPTS = ROOT / "ml" / "prompts"
ENTRIES = tomllib.loads((ROOT / "ml/registry/models.toml").read_text())["entry"]
PINS = {
    "extract-ct-v1": "74347b69057511dcca9dfaf4d95784889c880faac87d1a16270fd20e9b5c2d5a",
    "extract-v1": "ddc0d3186c03f9956139259c94067334bdbbff2a3db7a19d9c12c7c5fec32436",
    "extract-v2": "f3f900ef630ae9918c1939fb9cc749d811d0b5ec10f97f57edbe74d07be49435",
}


def _digest(d: Path) -> str:
    h = hashlib.sha256()
    for f in sorted(p for p in d.rglob("*") if p.is_file()):
        h.update(f.relative_to(d).as_posix().encode() + b"\0" + f.read_bytes() + b"\0")
    return h.hexdigest()


def test_every_prompt_dir_is_registered_pinned_and_vice_versa():
    dirs = {p.name for p in PROMPTS.iterdir() if p.is_dir()}
    registered = {e["id"] for e in ENTRIES if e["kind"] == "prompt"}
    assert dirs == registered == set(PINS)


def test_a_released_prompt_is_never_edited_in_place():
    changed = [n for n, pin in PINS.items() if _digest(PROMPTS / n) != pin]
    assert not changed, f"{changed}: add a new -vN directory + registry entry instead of editing"


def test_the_version_the_worker_ships_and_stores_is_a_live_registered_prompt():
    prompts_py = (ROOT / "apps/worker/src/medilens_worker/extraction/prompts.py").read_text()
    version = re.search(r'^PROMPT_VERSION = "([^"]+)"', prompts_py, re.M).group(1)
    entry = next(e for e in ENTRIES if e["kind"] == "prompt" and e["id"] == version)
    assert entry["status"] != "retired"
    service = (ROOT / "apps/worker/src/medilens_worker/extraction/service.py").read_text()
    assert re.search(r"^\s+prompt_version: str$", service, re.M)  # stored on every result
    assert re.search(r"^\s+PROMPT_VERSION,$", service, re.M)  # ...with the shipped version


def test_gateway_cache_is_keyed_by_prompt_version_so_a_change_never_serves_old_answers():
    gateway = (ROOT / "apps/ai-gateway/src/medilens_ai_gateway/gateway.py").read_text()
    assert "self.config.prompt_version" in gateway.split("scope = (")[1].split(")")[0]


def test_eval_workflow_gates_prompt_and_extraction_changes_on_pull_requests():
    wf = (ROOT / ".github/workflows/eval.yml").read_text()
    head = wf.split("jobs:")[0]
    assert "pull_request:" in head and '"ml/**"' in head
    assert '"apps/worker/src/medilens_worker/extraction/**"' in head
    assert "continue-on-error" not in wf  # the eval must be able to fail the PR
    assert "python -m extraction_eval run" in wf
