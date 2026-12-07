#!/usr/bin/env python3
"""Re-encrypt the PHI documents bucket from the old `phi` CMK to `phi_docs` (ADR-0016).

Copy-in-place: CopyObject onto the same key with SSE-KMS under the target key, MetadataDirective
and TaggingDirective COPY (content type, user metadata and tags are kept; ACLs are not, and the
buckets use bucket-owner-enforced). Idempotent: an object whose HeadObject already reports the
target key is skipped. DRY-RUN BY DEFAULT: nothing is written without --apply.

Scope: the CURRENT version of each key only (list_objects_v2). The copy pins the version that was
inspected (CopySource VersionId), so a concurrent overwrite fails instead of being clobbered; the
copy creates a new current version and older versions stay under the old CMK. Keep the old CMK
until the noncurrent versions have expired or been purged. CopyObject caps at 5 GiB per object
(documents are far below that; a larger object is reported as a failure).

Object bodies are never read or logged. Keys are opaque ids; no profile data is in them.
Credentials come from the standard AWS chain; this script never takes or stores any.
"""

from __future__ import annotations

import argparse
import logging
import sys
from dataclasses import dataclass, field
from typing import Any

from botocore.exceptions import BotoCoreError, ClientError

log = logging.getLogger("phi_migration.reencrypt")


@dataclass
class Summary:
    scanned: int = 0
    skipped: int = 0  # already under the target key
    to_copy: int = 0  # dry-run: would be re-encrypted
    copied: int = 0
    failed: list[str] = field(default_factory=list)

    def line(self) -> str:
        return (
            f"scanned={self.scanned} already_target={self.skipped} would_copy={self.to_copy} "
            f"copied={self.copied} failed={len(self.failed)}"
        )


def _key_id(value: str | None) -> str:
    """Compare key ids and ARNs alike: 'arn:...:key/<id>' -> '<id>'."""
    return (value or "").rsplit("/", 1)[-1]


def is_target(head: dict[str, Any], target_key: str) -> bool:
    return head.get("ServerSideEncryption") == "aws:kms" and _key_id(
        head.get("SSEKMSKeyId")
    ) == _key_id(target_key)


def reencrypt(
    s3: Any, bucket: str, target_key: str, *, prefix: str = "", apply: bool = False
) -> Summary:
    out = Summary()
    pages = s3.get_paginator("list_objects_v2").paginate(Bucket=bucket, Prefix=prefix)
    for page in pages:
        for obj in page.get("Contents", []):
            key = obj["Key"]
            out.scanned += 1
            try:
                head = s3.head_object(Bucket=bucket, Key=key)
                if is_target(head, target_key):
                    out.skipped += 1
                    continue
                if not apply:
                    out.to_copy += 1
                    log.info("would re-encrypt key=%s", key)
                    continue
                source: dict[str, str] = {"Bucket": bucket, "Key": key}
                if head.get("VersionId"):
                    source["VersionId"] = head["VersionId"]
                s3.copy_object(
                    Bucket=bucket,
                    Key=key,
                    CopySource=source,
                    ServerSideEncryption="aws:kms",
                    SSEKMSKeyId=target_key,
                    BucketKeyEnabled=True,
                    MetadataDirective="COPY",
                    TaggingDirective="COPY",
                )
                if not is_target(s3.head_object(Bucket=bucket, Key=key), target_key):
                    raise RuntimeError("post-copy key mismatch")
                out.copied += 1
            except (ClientError, BotoCoreError, RuntimeError) as exc:
                reason = (
                    exc.response["Error"]["Code"]
                    if isinstance(exc, ClientError)
                    else type(exc).__name__
                )
                out.failed.append(key)
                log.error("failed key=%s reason=%s", key, reason)
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("--bucket", required=True)
    ap.add_argument("--target-key-id", required=True, help="phi_docs CMK id or ARN")
    ap.add_argument("--prefix", default="")
    ap.add_argument("--endpoint-url", default=None, help="LocalStack only; omit for AWS")
    ap.add_argument("--apply", action="store_true", help="write; default is a dry run")
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    import boto3  # deferred: keeps --help and unit imports light

    s3 = boto3.client("s3", endpoint_url=args.endpoint_url)
    res = reencrypt(s3, args.bucket, args.target_key_id, prefix=args.prefix, apply=args.apply)
    log.info("%s %s", "APPLY" if args.apply else "DRY-RUN", res.line())
    return 1 if res.failed else 0


if __name__ == "__main__":
    sys.exit(main())
