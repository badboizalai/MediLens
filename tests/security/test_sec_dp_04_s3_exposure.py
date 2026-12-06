"""SEC-DP-04: S3 Block Public Access, TLS-only policy, BucketOwnerEnforced, versioning, audit lock."""

import re
from collections.abc import Callable

F = "modules/storage/main.tf"


def test_sec_dp_04_block_public_access_all_four_on_data_and_log_buckets(
    tf: Callable[[str, str], str],
) -> None:
    for name in ("this", "logs"):
        b = tf(F, f'resource "aws_s3_bucket_public_access_block" "{name}"')
        for flag in (
            "block_public_acls",
            "block_public_policy",
            "ignore_public_acls",
            "restrict_public_buckets",
        ):
            assert re.search(rf"{flag}\s*=\s*true", b), f"{name}.{flag}"


def test_sec_dp_04_owner_enforced_and_versioned(tf: Callable[[str, str], str]) -> None:
    for name in ("this", "logs"):
        assert "BucketOwnerEnforced" in tf(
            F, f'resource "aws_s3_bucket_ownership_controls" "{name}"'
        )
        assert re.search(
            r'status\s*=\s*"Enabled"', tf(F, f'resource "aws_s3_bucket_versioning" "{name}"')
        )


def test_sec_dp_04_policy_denies_plain_http(tf: Callable[[str, str], str]) -> None:
    for name in ("bucket", "logs"):
        doc = tf(F, f'data "aws_iam_policy_document" "{name}"')
        deny_insecure = r'effect\s*=\s*"Deny"[\s\S]*?aws:SecureTransport[\s\S]*?"false"'
        assert re.search(deny_insecure, doc), name


def test_sec_dp_04_audit_bucket_is_object_locked_compliance(tf: Callable[[str, str], str]) -> None:
    assert re.search(
        r'object_lock_enabled\s*=\s*each\.key == "audit"', tf(F, 'resource "aws_s3_bucket" "this"')
    )
    lock = tf(F, 'resource "aws_s3_bucket_object_lock_configuration" "audit"')
    assert re.search(r'mode\s*=\s*"COMPLIANCE"', lock)
