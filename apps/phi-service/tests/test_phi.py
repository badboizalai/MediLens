import copy
import logging
import os
import time
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient
from medilens_phi.crypto import AesGcmEncryptor, DecryptionError
from medilens_phi.main import create_app
from medilens_phi.repository import InMemoryProfileKeyRepository, InMemorySubjectRepository
from medilens_phi.service import ProfileKeyDestroyed, SubjectService
from medilens_phi.service_token import mint

SECRET = "test-secret"  # noqa: S105


class _Headers(dict):
    """Fresh single-use token on every access (nonces are one-shot)."""

    def __getitem__(self, k):
        return f"Bearer {mint(SECRET, caller='api', audience='phi-service')}"

    def items(self):
        return [("Authorization", self["Authorization"])]

    def keys(self):
        return ["Authorization"]


H = _Headers()
PHI = {
    "display_name": "Nguyen Test Van",
    "birth_date": "1990",
    "phone": "0900000000",
    "email": "synthetic@example.test",
}
BODY = {**PHI, "profile_id": "prof_a"}


@pytest.fixture
def repo():
    return InMemorySubjectRepository()


@pytest.fixture
def keys():
    return InMemoryProfileKeyRepository()


@pytest.fixture
def client(repo, keys):
    enc = AesGcmEncryptor(os.urandom(32))
    return TestClient(create_app(service_secret=SECRET, encryptor=enc, repo=repo, keys=keys))


def test_encryptor_roundtrip_and_tamper():
    enc = AesGcmEncryptor(os.urandom(32))
    dek = enc.new_data_key()
    blob = enc.encrypt(dek, b"secret", b"ctx")
    assert b"secret" not in blob
    assert enc.decrypt(dek, blob, b"ctx") == b"secret"
    with pytest.raises(DecryptionError):
        enc.decrypt(dek, blob[:-1] + bytes([blob[-1] ^ 1]), b"ctx")
    with pytest.raises(DecryptionError):
        enc.decrypt(dek, blob, b"other-ctx")


def test_create_get_roundtrip_and_stored_encrypted(client, repo):
    key = client.post("/v1/subjects", json=BODY, headers=H).json()["subject_key"]
    assert client.get(f"/v1/subjects/{key}", headers=H).json() == {"subject_key": key, **PHI}
    stored = repo.get(key).fields
    assert all(PHI[k].encode() not in v for k, v in stored.items())


def test_tampered_ciphertext_detected(client, repo):
    key = client.post("/v1/subjects", json=BODY, headers=H).json()["subject_key"]
    rec = repo.get(key)
    b = rec.fields["email"]
    rec.fields["email"] = b[:-1] + bytes([b[-1] ^ 1])
    assert client.get(f"/v1/subjects/{key}", headers=H).status_code == 500


def test_ciphertext_swap_between_fields_detected(client, repo):
    key = client.post("/v1/subjects", json=BODY, headers=H).json()["subject_key"]
    f = repo.get(key).fields
    f["phone"], f["email"] = f["email"], f["phone"]
    assert client.get(f"/v1/subjects/{key}", headers=H).status_code == 500


def _bad_tokens():
    good = mint(SECRET, caller="api", audience="phi-service")
    p, sig = good.split(".")
    other = mint(SECRET, caller="api", audience="ai-gateway")
    return {
        "missing": {},
        "garbage": {"Authorization": "Bearer wrong"},
        "expired": {
            "Authorization": "Bearer "
            + mint(SECRET, caller="api", audience="phi-service", now=time.time() - 600)
        },
        "wrong_audience": {"Authorization": f"Bearer {other}"},
        "tampered": {"Authorization": f"Bearer {p[:-2]}xx.{sig}"},
        "wrong_secret": {
            "Authorization": "Bearer " + mint("other", caller="api", audience="phi-service")
        },
    }


@pytest.mark.parametrize("headers", _bad_tokens().values(), ids=_bad_tokens().keys())
def test_unauthorized(client, headers):
    assert client.post("/v1/subjects", json=BODY, headers=headers).status_code == 401
    assert client.get("/v1/subjects/x", headers=headers).status_code == 401
    assert client.delete("/v1/subjects/x", headers=headers).status_code == 401
    assert client.delete("/v1/profiles/prof_a/key", headers=headers).status_code == 401


def test_no_token_configured_denies_all():
    c = TestClient(create_app(service_secret="", encryptor=AesGcmEncryptor(os.urandom(32))))
    assert c.get("/v1/subjects/x", headers=H).status_code == 401


def test_replayed_token_rejected(client):
    h = {"Authorization": H["Authorization"]}
    assert client.get("/v1/subjects/x", headers=h).status_code == 404
    assert client.get("/v1/subjects/x", headers=h).status_code == 401


def test_ephemeral_kek_refused_outside_local(monkeypatch):
    monkeypatch.delenv("PHI_KEK_B64", raising=False)
    for env in ("prod", "staging", "dev", None):
        if env is None:
            monkeypatch.delenv("ENV", raising=False)
        else:
            monkeypatch.setenv("ENV", env)
        with pytest.raises(RuntimeError, match="PHI_KEK_B64"):
            create_app(service_secret=SECRET)
    monkeypatch.setenv("ENV", "local")
    create_app(service_secret=SECRET)


def test_delete_subject_removes_row(client, repo):
    key = client.post("/v1/subjects", json=BODY, headers=H).json()["subject_key"]
    assert client.delete(f"/v1/subjects/{key}", headers=H).status_code == 204
    assert client.get(f"/v1/subjects/{key}", headers=H).status_code == 404
    assert client.delete(f"/v1/subjects/{key}", headers=H).status_code == 404
    assert repo.get(key) is None


def test_no_phi_in_logs(client, caplog):
    caplog.set_level(logging.DEBUG)
    key = client.post("/v1/subjects", json=BODY, headers=H).json()["subject_key"]
    client.get(f"/v1/subjects/{key}", headers=H)
    client.delete(f"/v1/subjects/{key}", headers=H)
    client.delete("/v1/profiles/prof_a/key", headers=H)
    text = caplog.text
    assert all(f"phi.{op}" in text for op in ("create", "read", "delete", "shred"))
    assert not any(v in text for v in PHI.values())


def _create(client, profile_id="prof_a", **phi):
    body = {**PHI, **phi, "profile_id": profile_id}
    return client.post("/v1/subjects", json=body, headers=H).json()["subject_key"]


def test_one_wrapped_dek_per_profile_used_for_every_record(client, keys):
    k1 = _create(client)
    wrapped = keys.get("prof_a")
    k2 = _create(client, email="second@example.test")
    assert keys.get("prof_a") == wrapped  # second record reused the profile DEK
    assert client.get(f"/v1/subjects/{k1}", headers=H).json()["email"] == PHI["email"]
    assert client.get(f"/v1/subjects/{k2}", headers=H).json()["email"] == "second@example.test"


def test_wrapped_dek_bound_to_profile_id(client, keys):
    k1 = _create(client, profile_id="prof_a")
    _create(client, profile_id="prof_b")
    keys._keys["prof_a"] = keys.get("prof_b")  # swap in another profile's wrapped key
    assert client.get(f"/v1/subjects/{k1}", headers=H).status_code == 500


def test_shred_profile_defeats_backup_copy(client, repo, keys):
    k1, k2 = _create(client), _create(client)
    backup = {k: copy.deepcopy(repo.get(k)) for k in (k1, k2)}  # ciphertext rows only
    assert client.delete("/v1/profiles/prof_a/key", headers=H).status_code == 204
    assert keys.get("prof_a") is None
    for k, row in backup.items():
        repo.delete(k)
        repo.add(row)  # restore from backup
        r = client.get(f"/v1/subjects/{k}", headers=H)
        assert r.status_code == 410 and r.json() == {"detail": "profile data key destroyed"}


def test_shred_is_idempotent_and_blocks_new_records(client):
    _create(client)
    assert client.delete("/v1/profiles/prof_a/key", headers=H).status_code == 204
    assert client.delete("/v1/profiles/prof_a/key", headers=H).status_code == 204
    assert client.delete("/v1/profiles/never_seen/key", headers=H).status_code == 204
    assert client.post("/v1/subjects", json=BODY, headers=H).status_code == 410


def test_shred_one_profile_leaves_others_readable(client):
    ka, kb = _create(client, profile_id="prof_a"), _create(client, profile_id="prof_b")
    client.delete("/v1/profiles/prof_a/key", headers=H)
    assert client.get(f"/v1/subjects/{ka}", headers=H).status_code == 410
    assert client.get(f"/v1/subjects/{kb}", headers=H).json() == {"subject_key": kb, **PHI}


def test_create_requires_profile_id(client):
    assert client.post("/v1/subjects", json=PHI, headers=H).status_code == 422


class _SlowMissKeys(InMemoryProfileKeyRepository):
    """Widens the get-miss -> store window so concurrent first creates all see 'no key'."""

    def get(self, profile_id):
        wrapped = super().get(profile_id)
        if wrapped is None:
            time.sleep(0.05)
        return wrapped


def test_concurrent_first_creates_share_one_dek():
    repo, keys = InMemorySubjectRepository(), _SlowMissKeys()
    svc = SubjectService(repo, keys, AesGcmEncryptor(os.urandom(32)))
    with ThreadPoolExecutor(16) as pool:
        subject_keys = list(pool.map(lambda _: svc.create("prof_new", PHI), range(16)))
    assert all(svc.get(k) == PHI for k in subject_keys)  # no record under a lost DEK


class _ShredDuringWrap(AesGcmEncryptor):
    """A shred lands after create saw 'no key' but before it stores its fresh DEK."""

    keys: InMemoryProfileKeyRepository

    def wrap(self, dek, aad):
        self.keys.destroy("prof_a")
        return super().wrap(dek, aad)


def test_create_racing_shred_never_stores_a_new_key():
    repo, keys = InMemorySubjectRepository(), InMemoryProfileKeyRepository()
    enc = _ShredDuringWrap(os.urandom(32))
    enc.keys = keys
    svc = SubjectService(repo, keys, enc)
    with pytest.raises(ProfileKeyDestroyed):
        svc.create("prof_a", PHI)
    assert keys.get("prof_a") is None
    with pytest.raises(ProfileKeyDestroyed):
        SubjectService(repo, keys, AesGcmEncryptor(os.urandom(32))).create("prof_a", PHI)
