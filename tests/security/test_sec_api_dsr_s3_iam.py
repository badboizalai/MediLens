"""R13-D80 / R14-03: the API task role can do the DSR S3 erase, and nothing wider."""

import re
from collections.abc import Callable

import pytest

NEEDED = {
    "s3:ListBucket",
    "s3:ListBucketVersions",
    "s3:ListBucketMultipartUploads",
    "s3:DeleteObject",
    "s3:DeleteObjectVersion",
    "s3:AbortMultipartUpload",
}


@pytest.fixture(params=["staging", "prod"])
def policy(request: pytest.FixtureRequest, tf: Callable[[str, str], str]) -> str:
    return tf(f"envs/{request.param}/services.tf", 'data "aws_iam_policy_document" "api_task"')


def test_api_role_has_every_dsr_s3_action(policy: str) -> None:
    assert NEEDED <= set(re.findall(r'"(s3:\w+)"', policy))


def test_api_role_s3_is_least_privilege(policy: str) -> None:
    assert "s3:*" not in policy
    assert not re.search(r'resources\s*=\s*\[[^\]]*"(\*|arn:aws:s3:::\*[^"]*)"', policy)


def test_api_role_lists_only_user_data_prefixes(policy: str) -> None:
    lists = [s for s in re.split(r"\n  statement \{", policy) if '"s3:ListBucket"' in s]
    assert len(lists) == 2  # quarantine + phi
    assert all("s3:prefix" in s for s in lists)
