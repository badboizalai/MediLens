"""S3 Object Lock adapter for the audit anchor (bucket: infra/terraform/modules/storage, "audit").

The bucket's default COMPLIANCE retention makes each daily object immutable; the conditional PUT
(If-None-Match) keeps a re-run from adding a second version for the same day.
"""

import json
from datetime import date
from typing import Any

import boto3
from botocore.exceptions import ClientError

from medilens.modules.audit.domain.anchor import Anchor

_PREFIX = "audit-anchors/"


class S3AnchorStore:
    def __init__(self, bucket: str, client: Any | None = None) -> None:
        self._bucket = bucket
        # Region/endpoint come from the standard AWS_* env vars.
        self._client = client or boto3.client("s3")

    def latest(self) -> Anchor | None:
        pages = self._client.get_paginator("list_objects_v2").paginate(
            Bucket=self._bucket, Prefix=_PREFIX
        )
        keys = [o["Key"] for page in pages for o in page.get("Contents", [])]
        if not keys:
            return None
        body = json.loads(
            self._client.get_object(Bucket=self._bucket, Key=max(keys))["Body"].read()
        )
        return Anchor(date.fromisoformat(body["date"]), int(body["seq"]), body["head_hash"])

    def put_if_absent(self, anchor: Anchor) -> bool:
        body = {"date": anchor.day.isoformat(), "seq": anchor.seq, "head_hash": anchor.head_hash}
        try:
            self._client.put_object(
                Bucket=self._bucket,
                Key=f"{_PREFIX}{anchor.day.isoformat()}.json",
                Body=json.dumps(body).encode(),
                ContentType="application/json",
                IfNoneMatch="*",
                ChecksumAlgorithm="SHA256",  # Object Lock PUTs must carry an integrity checksum
            )
        except ClientError as e:
            if e.response["Error"]["Code"] == "PreconditionFailed":
                return False
            raise
        return True
