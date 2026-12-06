"""S21-T206b: CT series ZIP via S3 multipart upload, behind `ct_enabled` (off by default)."""

from typing import Any
from uuid import uuid4

import pytest
from medilens.core.config import Settings, get_settings
from medilens.modules.document.domain.models import (
    CT_MAX_BYTES,
    CT_MAX_PARTS,
    CT_PART_BYTES,
    CT_PRESIGN_TTL_SECONDS,
    ct_part_sizes,
)

from .conftest import PDF, Env

ZIP = b"PK\x03\x04synthetic-ct-series"


@pytest.fixture(autouse=True)
def ct_on(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(get_settings(), "ct_enabled", True)


def create(env: Env, profile: Any = None, **body: Any) -> Any:
    payload = {"content_type": "application/zip", "size_bytes": len(ZIP), **body}
    return env.client.post(f"/v1/profiles/{profile or env.alice_profile}/ct-uploads", json=payload)


def uploaded(env: Env, data: bytes = ZIP) -> str:
    """A CT upload whose single part has been PUT to storage, not yet completed."""
    r = create(env, size_bytes=len(data))
    assert r.status_code == 201, r.text
    upload_id: str = r.json()["upload_id"]
    env.storage.parts[f"quarantine/{env.alice_profile}/{upload_id}"][1] = data
    return upload_id


def rows(env: Env) -> list[tuple[Any, ...]]:
    return env.query("SELECT mime, status FROM clinical.documents")


def test_flag_is_off_by_default() -> None:
    assert Settings().ct_enabled is False


def test_flag_off_is_404_problem(env: Env, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(get_settings(), "ct_enabled", False)
    for r in (
        create(env),
        env.client.post(f"/v1/ct-uploads/{uuid4()}/complete"),
        env.client.delete(f"/v1/ct-uploads/{uuid4()}"),
    ):
        assert r.status_code == 404
        assert r.headers["content-type"].startswith("application/problem+json")
    assert rows(env) == []


def test_part_sizes_cover_the_file_within_s3_limits() -> None:
    assert CT_PART_BYTES >= 5 * 1024 * 1024 and CT_MAX_PARTS <= 10_000  # S3 multipart limits
    assert ct_part_sizes(1) == [1]
    assert ct_part_sizes(CT_PART_BYTES) == [CT_PART_BYTES]
    assert ct_part_sizes(CT_PART_BYTES + 1) == [CT_PART_BYTES, 1]
    assert len(ct_part_sizes(CT_MAX_BYTES)) == CT_MAX_PARTS
    assert sum(ct_part_sizes(CT_MAX_BYTES)) == CT_MAX_BYTES


def test_happy_path(env: Env) -> None:
    size = CT_PART_BYTES * 2 + 7
    r = create(env, size_bytes=size)
    assert r.status_code == 201, r.text
    body = r.json()
    upload_id = body["upload_id"]
    assert body["part_size"] == CT_PART_BYTES and body["method"] == "PUT"
    assert [p["part_number"] for p in body["parts"]] == [1, 2, 3]
    assert [p["size_bytes"] for p in body["parts"]] == [CT_PART_BYTES, CT_PART_BYTES, 7]
    key = f"quarantine/{env.alice_profile}/{upload_id}"
    assert all(key in p["url"] for p in body["parts"])  # server-chosen key only
    assert rows(env) == [("application/zip", "uploaded-pending")]

    env.storage.parts[key].update({1: ZIP, 2: b"x"})
    done = env.client.post(f"/v1/ct-uploads/{upload_id}/complete")
    assert done.status_code == 200, done.text
    assert done.json() == {
        "id": upload_id,
        "profile_id": str(env.alice_profile),
        "status": "uploaded",
    }
    assert rows(env) == [("application/zip", "uploaded")]
    assert env.query("SELECT event_type FROM clinical.outbox") == [("CtUploaded",)]
    # erase_user finds outbox rows by payload.profile_id: without it the row outlives the user
    assert env.query("SELECT payload ->> 'profile_id' FROM clinical.outbox") == [
        (str(env.alice_profile),)
    ]


def test_complete_is_idempotent(env: Env) -> None:
    upload_id = uploaded(env)
    assert env.client.post(f"/v1/ct-uploads/{upload_id}/complete").status_code == 200
    again = env.client.post(f"/v1/ct-uploads/{upload_id}/complete")
    assert again.status_code == 200 and again.json()["status"] == "uploaded"
    assert env.query("SELECT count(*) FROM clinical.outbox") == [(1,)]  # exactly one ct.intake


def test_rejected_complete_enqueues_nothing(env: Env) -> None:
    assert env.client.post(f"/v1/ct-uploads/{uploaded(env, PDF)}/complete").status_code == 415
    assert env.query("SELECT count(*) FROM clinical.outbox") == [(0,)]


def test_complete_after_lost_commit_succeeds(env: Env) -> None:
    # S3 already assembled the object (earlier complete whose DB commit was lost, or a race)
    upload_id = uploaded(env)
    key = f"quarantine/{env.alice_profile}/{upload_id}"
    env.storage.complete_multipart(key)
    r = env.client.post(f"/v1/ct-uploads/{upload_id}/complete")
    assert r.status_code == 200 and r.json()["status"] == "uploaded"
    assert rows(env) == [("application/zip", "uploaded")]


def test_complete_without_parts_is_409(env: Env) -> None:
    upload_id = create(env).json()["upload_id"]
    r = env.client.post(f"/v1/ct-uploads/{upload_id}/complete")
    assert r.status_code == 409 and r.json()["type"].endswith("upload-missing")
    assert rows(env) == [("application/zip", "uploaded-pending")]


def test_only_zip_is_accepted(env: Env) -> None:
    for ctype in ("application/pdf", "application/x-zip-compressed", "application/dicom"):
        assert create(env, content_type=ctype).status_code == 415
    assert rows(env) == []


def test_over_1_gib_is_413(env: Env) -> None:
    assert create(env, size_bytes=CT_MAX_BYTES + 1).status_code == 413
    assert create(env, size_bytes=CT_MAX_BYTES).status_code == 201


def test_non_zip_content_is_rejected_and_deleted(env: Env) -> None:
    upload_id = uploaded(env, PDF)
    r = env.client.post(f"/v1/ct-uploads/{upload_id}/complete")
    assert r.status_code == 415
    assert rows(env) == [("application/zip", "rejected")]
    assert env.storage.objects == {}


def test_abort(env: Env) -> None:
    upload_id = uploaded(env)
    r = env.client.delete(f"/v1/ct-uploads/{upload_id}")
    assert r.status_code == 204
    assert env.storage.parts == {}
    assert rows(env) == [("application/zip", "rejected")]
    assert env.client.delete(f"/v1/ct-uploads/{upload_id}").status_code == 204  # idempotent


def test_abort_deletes_an_assembled_object(env: Env) -> None:
    upload_id = uploaded(env)
    key = f"quarantine/{env.alice_profile}/{upload_id}"
    env.storage.complete_multipart(key)  # S3 completed, DB still pending
    assert env.client.delete(f"/v1/ct-uploads/{upload_id}").status_code == 204
    assert env.storage.objects == {}
    assert rows(env) == [("application/zip", "rejected")]


def test_abort_after_complete_is_409(env: Env) -> None:
    upload_id = uploaded(env)
    env.client.post(f"/v1/ct-uploads/{upload_id}/complete")
    assert env.client.delete(f"/v1/ct-uploads/{upload_id}").status_code == 409
    assert rows(env) == [("application/zip", "uploaded")]


def test_other_users_profile_is_404(env: Env) -> None:
    for pid in (env.bob_profile, uuid4()):
        r = create(env, profile=pid)
        assert r.status_code == 404
        assert r.headers["content-type"].startswith("application/problem+json")
    assert rows(env) == []


def test_idor_on_complete_and_abort(env: Env) -> None:
    upload_id = uploaded(env)
    env.as_user("bob")
    for method, path in (
        ("POST", f"/v1/ct-uploads/{upload_id}/complete"),
        ("DELETE", f"/v1/ct-uploads/{upload_id}"),
    ):
        foreign = env.client.request(method, path)
        missing = env.client.request(method, path.replace(upload_id, str(uuid4())))
        assert foreign.status_code == missing.status_code == 404
        assert foreign.json()["detail"] == missing.json()["detail"]
    assert rows(env) == [("application/zip", "uploaded-pending")]
    assert env.storage.parts  # bob's abort did not touch alice's upload


def test_regular_documents_are_not_ct_uploads(env: Env) -> None:
    r = env.client.post(
        f"/v1/profiles/{env.alice_profile}/documents",
        json={"content_type": "application/pdf", "size_bytes": len(PDF)},
    )
    doc_id = r.json()["document_id"]
    assert env.client.post(f"/v1/ct-uploads/{doc_id}/complete").status_code == 404
    assert env.client.delete(f"/v1/ct-uploads/{doc_id}").status_code == 404


def test_zip_is_not_accepted_on_the_regular_upload(env: Env) -> None:
    r = env.client.post(
        f"/v1/profiles/{env.alice_profile}/documents",
        json={"content_type": "application/zip", "size_bytes": len(ZIP)},
    )
    assert r.status_code == 415


# R10-03: re-presign part URLs of a slow upload
def represign(env: Env, upload_id: Any, *parts: tuple[int, int]) -> Any:
    body = {"parts": [{"part_number": n, "size_bytes": s} for n, s in parts]}
    return env.client.post(f"/v1/ct-uploads/{upload_id}/parts:presign", json=body)


def test_represign_uses_same_upload_id_and_key(env: Env) -> None:
    upload_id = create(env, size_bytes=CT_PART_BYTES + 5).json()["upload_id"]
    r = represign(env, upload_id, (2, 5), (1, CT_PART_BYTES))
    assert r.status_code == 200, r.text
    body = r.json()
    key = f"quarantine/{env.alice_profile}/{upload_id}"
    assert body["expires_in"] == CT_PRESIGN_TTL_SECONDS and body["method"] == "PUT"
    assert [p["part_number"] for p in body["parts"]] == [2, 1]
    assert all(f"{key}?uploadId=mpu-{key}" in p["url"] for p in body["parts"])


def test_represign_other_user_and_unknown_are_the_same_404(env: Env) -> None:
    upload_id = create(env).json()["upload_id"]
    env.as_user("bob")
    other = represign(env, upload_id, (1, 5))
    unknown = represign(env, uuid4(), (1, 5))
    assert other.status_code == unknown.status_code == 404
    assert other.json()["detail"] == unknown.json()["detail"]


def test_represign_unauthenticated_is_401() -> None:
    from fastapi.testclient import TestClient
    from medilens.main import create_app

    r = TestClient(create_app()).post(
        f"/v1/ct-uploads/{uuid4()}/parts:presign",
        json={"parts": [{"part_number": 1, "size_bytes": 5}]},
    )
    assert r.status_code == 401


def test_represign_after_complete_or_abort_is_409(env: Env) -> None:
    done = uploaded(env)
    assert env.client.post(f"/v1/ct-uploads/{done}/complete").status_code == 200
    assert represign(env, done, (1, 5)).status_code == 409
    aborted = create(env).json()["upload_id"]
    assert env.client.delete(f"/v1/ct-uploads/{aborted}").status_code == 204
    assert represign(env, aborted, (1, 5)).status_code == 409


@pytest.mark.parametrize(
    "parts",
    [
        [],
        [{"part_number": 0, "size_bytes": 5}],
        [{"part_number": CT_MAX_PARTS + 1, "size_bytes": 5}],
        [{"part_number": 1, "size_bytes": CT_PART_BYTES + 1}],
        [{"part_number": 1, "size_bytes": 5}, {"part_number": 1, "size_bytes": 5}],
        [{"part_number": n, "size_bytes": 5} for n in range(1, CT_MAX_PARTS + 2)],
    ],
)
def test_represign_validation_is_400(env: Env, parts: list[dict[str, int]]) -> None:
    upload_id = create(env).json()["upload_id"]
    r = env.client.post(f"/v1/ct-uploads/{upload_id}/parts:presign", json={"parts": parts})
    assert r.status_code == 400


def test_represign_flag_off_is_404(env: Env, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(get_settings(), "ct_enabled", False)
    assert represign(env, uuid4(), (1, 5)).status_code == 404


def test_represign_rate_limit_is_429_with_retry_after(
    env: Env, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(get_settings(), "upload_requests_per_minute", 1)
    upload_id = create(env).json()["upload_id"]  # consumes the only hit of this minute
    r = represign(env, upload_id, (1, 5))
    assert r.status_code == 429
    assert r.headers["content-type"].startswith("application/problem+json")
    assert int(r.headers["retry-after"]) > 0
