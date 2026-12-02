"""Tests for tools/check_runbooks.py (synthetic tree)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import check_runbooks as c  # noqa: E402


def _tree(tmp_path: Path, tf: str, runbooks: list[str]) -> Path:
    mod = tmp_path / c.MODULE
    mod.mkdir(parents=True)
    (mod / "main.tf").write_text(tf)
    (tmp_path / "docs/runbooks").mkdir(parents=True)
    for r in runbooks:
        (tmp_path / "docs/runbooks" / r).write_text("# rb\n")
    return tmp_path


def test_all_present(tmp_path):
    root = _tree(tmp_path, 'a = { runbook = "docs/runbooks/x.md" }', ["x.md"])
    assert c.missing_runbooks(root) == []


def test_missing_reported(tmp_path):
    root = _tree(
        tmp_path,
        'a = { runbook = "docs/runbooks/x.md" }\nb = { runbook = "docs/runbooks/y.md" }',
        ["x.md"],
    )
    assert c.missing_runbooks(root) == ["docs/runbooks/y.md"]


def test_no_alarms_is_a_failure(tmp_path):
    assert c.missing_runbooks(_tree(tmp_path, "", [])) == ["<no runbooks declared>"]


def test_real_repo_is_clean():
    assert c.missing_runbooks(Path(__file__).resolve().parent.parent) == []
