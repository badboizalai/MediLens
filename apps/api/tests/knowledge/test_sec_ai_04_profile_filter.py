"""SEC-AI-04: the retrieval query itself filters by profile_id (D95: code filter AND RLS)."""

from medilens.modules.knowledge.infra.hashing_embedder import HashingEmbedder
from medilens.modules.knowledge.infra.sql_repository import SqlKnowledgeRepository
from sqlalchemy.orm import Session

from .conftest import Env


def test_repo_search_filters_by_profile_without_rls(env: Env) -> None:
    """Session runs as the superuser (RLS bypassed): only the WHERE clause can hide Bob's chunk."""
    env.index(env.bob, "bob private marker zebra", "bob-1")
    env.index(env.alice, "alice own note", "alice-1")
    vec = HashingEmbedder().embed("bob private marker zebra")
    with Session(env.engine) as s:
        repo = SqlKnowledgeRepository(s)
        assert {h.profile_id for h in repo.search(env.alice, vec, 10, True)} == {env.alice}
        assert {h.profile_id for h in repo.search(env.bob, vec, 10, True)} == {env.bob}
