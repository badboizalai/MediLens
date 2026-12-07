"""R17-19: api/worker get the runtime config the code reads; Redis is private, encrypted, authenticated."""

import re
from collections.abc import Callable
from pathlib import Path

import pytest

TF = Path(__file__).resolve().parents[2] / "infra" / "terraform"
ENVS = ["staging", "prod"]


def _svc(env: str, name: str) -> str:
    text = (TF / "envs" / env / "services.tf").read_text()
    m = re.search(rf'module "{name}" \{{\n(.*?)\n\}}\n', text, re.S)
    assert m
    return m.group(1)


@pytest.mark.parametrize("env", ENVS)
def test_api_and_worker_database_urls_come_from_secrets(env: str) -> None:
    assert re.search(r"DATABASE_URL\s*=\s*var\.api_database_url_secret_arn", _svc(env, "api"))
    assert re.search(
        r"WORKER_DATABASE_URL\s*=\s*var\.worker_database_url_secret_arn", _svc(env, "worker")
    )
    for name in ("api", "worker"):  # a URL must never be a plain env value
        env_block = re.search(r"environment = \{(.*?)\n  \}", _svc(env, name), re.S)
        assert env_block and "DATABASE_URL" not in env_block.group(1)


@pytest.mark.parametrize("env", ENVS)
def test_api_uses_redis_for_revocation_and_limits(env: str) -> None:
    api = _svc(env, "api")
    assert re.search(r'MEDILENS_OIDC_REVOCATION_BACKEND\s*=\s*"redis"', api)
    assert re.search(r'RATE_LIMIT_BACKEND\s*=\s*"redis"', api)
    assert re.search(r"REDIS_URL\s*=\s*var\.redis_url_secret_arn", api)


@pytest.mark.parametrize("env", ENVS)
def test_redis_is_private_encrypted_and_authenticated(
    env: str, tf: Callable[[str, str], str]
) -> None:
    rg = tf(f"envs/{env}/cache.tf", 'resource "aws_elasticache_replication_group" "cache"')
    assert "at_rest_encryption_enabled = true" in rg
    assert "kms_key_id                 = aws_kms_key.data.arn" in rg
    assert "transit_encryption_enabled = true" in rg
    assert "data.aws_secretsmanager_secret_version.redis_auth.secret_string" in rg
    assert "security_group_ids         = [aws_security_group.cache.id]" in rg
    assert "tags" in rg
    ingress = tf(
        f"envs/{env}/cache.tf", 'resource "aws_vpc_security_group_ingress_rule" "cache_from_app"'
    )
    assert "referenced_security_group_id = module.network.app_security_group_id" in ingress
    assert "cidr_" not in ingress
    assert "worker_subnet_ids" in tf(
        f"envs/{env}/cache.tf", 'resource "aws_elasticache_subnet_group" "cache"'
    )


def test_prod_redis_is_highly_available() -> None:
    text = (TF / "envs/prod/cache.tf").read_text()
    assert "num_cache_clusters         = 2" in text and "automatic_failover_enabled = true" in text
