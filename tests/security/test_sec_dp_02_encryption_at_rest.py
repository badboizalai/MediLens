"""SEC-DP-01/02: CMKs with rotation for S3 data buckets, RDS, SQS; TLS forced on RDS."""

import re
from collections.abc import Callable


def test_sec_dp_02_kms_keys_rotate(tf: Callable[[str, str], str]) -> None:
    key = tf("modules/storage/main.tf", 'resource "aws_kms_key" "this"')
    assert re.search(r"enable_key_rotation\s*=\s*true", key)


def test_sec_dp_02_data_buckets_use_the_per_class_cmk(tf: Callable[[str, str], str]) -> None:
    sse = tf(
        "modules/storage/main.tf",
        'resource "aws_s3_bucket_server_side_encryption_configuration" "this"',
    )
    assert re.search(r'sse_algorithm\s*=\s*"aws:kms"', sse)
    assert "aws_kms_key.this[local.bucket_key[each.key]].arn" in sse


def test_sec_dp_02_rds_encrypted_with_cmk_and_never_public(tf: Callable[[str, str], str]) -> None:
    db = tf("modules/rds-postgres/main.tf", 'resource "aws_db_instance" "this"')
    assert re.search(r"storage_encrypted\s*=\s*true", db)
    assert re.search(r"kms_key_id\s*=\s*var\.kms_key_arn", db)
    assert re.search(r"publicly_accessible\s*=\s*false", db)


def test_sec_dp_01_rds_forces_tls(tf: Callable[[str, str], str]) -> None:
    pg = tf("modules/rds-postgres/main.tf", 'resource "aws_db_parameter_group" "this"')
    assert re.search(r'name\s*=\s*"rds\.force_ssl"\s*\n\s*value\s*=\s*"1"', pg)


def test_sec_dp_02_sqs_queues_encrypted_with_cmk(tf: Callable[[str, str], str]) -> None:
    for name in ("dlq", "this"):
        q = tf("modules/sqs/main.tf", f'resource "aws_sqs_queue" "{name}"')
        assert re.search(r"kms_master_key_id\s*=\s*var\.kms_key_arn", q), name


def test_sec_dp_01_alb_terminates_tls_12_plus_and_redirects_http(
    tf: Callable[[str, str], str],
) -> None:
    for name in ("https", "https_blue_green", "test"):
        ln = tf("modules/alb/main.tf", f'resource "aws_lb_listener" "{name}"')
        assert re.search(r'protocol\s*=\s*"HTTPS"', ln), name
        tls12_floor = r'ssl_policy\s*=\s*"ELBSecurityPolicy-TLS13-1-2-'
        assert re.search(tls12_floor, ln), name
    redirect = tf("modules/alb/main.tf", 'resource "aws_lb_listener" "http_redirect"')
    assert 'type = "redirect"' in re.sub(r"\s+", " ", redirect) and "HTTPS" in redirect
