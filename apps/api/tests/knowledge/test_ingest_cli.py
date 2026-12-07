"""Ingest CLI without a database: repository and engine are faked."""

from pathlib import Path

import pytest
from medilens.modules.knowledge import ingest
from sqlalchemy import create_engine

ARTICLE = """---
id: {id}
title_vi: "Tiêu đề"
title_en: "Title"
sources:
  - title: "WHO"
    url: https://example.org/a
cso_review_date: null
---

## Tiếng Việt

Đoạn một.
"""


class _Repo:
    replaced: list[str] = []

    def __init__(self, session) -> None:
        pass

    def replace_article(self, article_id, chunks) -> None:
        self.replaced.append(article_id)
        assert chunks  # every article yields embedded chunks


@pytest.fixture(autouse=True)
def _fake_repo(monkeypatch):
    _Repo.replaced = []
    monkeypatch.setattr(ingest, "SqlKnowledgeRepository", _Repo)


def test_ingest_dir_reads_only_ka_files_in_sorted_order(tmp_path: Path) -> None:
    (tmp_path / "KA-002.md").write_text(ARTICLE.format(id="KA-002"), "utf-8")
    (tmp_path / "KA-001.md").write_text(ARTICLE.format(id="KA-001"), "utf-8")
    (tmp_path / "README.md").write_text("not an article", "utf-8")
    assert ingest.ingest_dir(None, tmp_path) == ["KA-001", "KA-002"]
    assert _Repo.replaced == ["KA-001", "KA-002"]


def test_ingest_dir_empty_directory_is_a_noop(tmp_path: Path) -> None:
    assert ingest.ingest_dir(None, tmp_path) == []


def test_ingest_dir_rejects_malformed_article(tmp_path: Path) -> None:
    (tmp_path / "KA-009.md").write_text("no front matter", "utf-8")
    with pytest.raises(Exception):  # noqa: B017,PT011 - any parse error must surface, not be skipped
        ingest.ingest_dir(None, tmp_path)
    assert _Repo.replaced == []


@pytest.mark.parametrize("argv", [["prog"], ["prog", "a", "b"]])
def test_main_usage_error_does_not_touch_the_database(argv, monkeypatch, capsys) -> None:
    monkeypatch.setattr(ingest, "make_engine", lambda: pytest.fail("must not connect"))
    assert ingest.main(argv) == 2
    assert "usage:" in capsys.readouterr().out


def test_main_ingests_and_reports_count(tmp_path: Path, monkeypatch, capsys) -> None:
    (tmp_path / "KA-001.md").write_text(ARTICLE.format(id="KA-001"), "utf-8")
    monkeypatch.setattr(ingest, "make_engine", lambda: create_engine("sqlite://"))
    assert ingest.main(["prog", str(tmp_path)]) == 0
    assert "ingested 1 articles" in capsys.readouterr().out
    assert _Repo.replaced == ["KA-001"]
