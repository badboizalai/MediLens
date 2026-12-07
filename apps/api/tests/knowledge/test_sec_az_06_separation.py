"""SEC-AZ-06: an article is `reviewed` only with a reviewer who is not its author."""

import pytest
from medilens.modules.knowledge.domain.models import chunk_article

from .conftest import ARTICLES


def _raw(date: str = "2026-11-01", reviewer: str = "dr-b", author: str = "alice") -> str:
    return f"""---
id: KA-999
title_vi: "Tiêu đề"
title_en: "Title"
author: {author}
cso_review_date: {date}
reviewer: {reviewer}
---

## English

Para one.
"""


def _reviewed(raw: str) -> bool:
    return chunk_article(raw)[1][0].reviewed


def test_distinct_reviewer_is_approved() -> None:
    assert _reviewed(_raw())


@pytest.mark.parametrize(
    "raw",
    [
        _raw(reviewer="alice"),
        _raw(reviewer=" Alice "),  # normalised: case/space cannot dodge the check
        _raw(reviewer="null"),
        _raw(reviewer=""),
        _raw(author="null"),  # no author on record: separation cannot be shown
        _raw(date="null"),
    ],
)
def test_self_or_missing_approval_is_not_reviewed(raw: str) -> None:
    assert not _reviewed(raw)


def test_existing_synthetic_articles_still_parse_unreviewed() -> None:
    files = sorted(ARTICLES.glob("KA-*.md"))
    assert files
    for p in files:
        assert not _reviewed(p.read_text("utf-8")), p.name
