"""SEC-AZ-06: non-string front-matter cannot dodge the author != reviewer check."""

from medilens.modules.knowledge.domain.models import is_approved


def test_list_valued_reviewer_equal_to_author_is_not_approved() -> None:
    meta = {"author": "alice", "reviewer": ["alice"], "cso_review_date": "2026-11-01"}
    assert not is_approved(meta)
