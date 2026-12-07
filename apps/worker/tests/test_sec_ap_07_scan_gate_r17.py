"""R17-06 SEC-AP-07: with the scan gate on, an EICAR-carrying upload is rejected end to end.

Real path: queue message -> runner.handle -> REGISTRY["document.validate"] -> validate_upload.
Only the S3 adapter is fake: it plays GuardDuty by tagging EICAR bytes THREATS_FOUND (no network).
PDF-based so it runs without the optional cv2 extra (the PNG scan tests in intake/ skip without it).
"""

import json
from pathlib import Path

import pytest
from medilens_worker.intake.validate import validate_upload
from medilens_worker.jobs.registry import REGISTRY, JobSpec
from medilens_worker.ocr import service
from medilens_worker.ocr.service import InMemoryPageStore
from medilens_worker.pipeline.idempotency import InMemoryIdempotencyStore
from medilens_worker.pipeline.runner import handle
from medilens_worker.pipeline.state import DocStatus, StatusRepo
from medilens_worker.queue.memory import InMemoryQueue

# Split so on-disk scanners do not quarantine this source file; joined at runtime.
EICAR = ("X5O!P%@AP[4\\PZX54(P^)7CC)7}$" + "EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*").encode()
KEY = "quarantine/p1/d1"
TAIL = b"\ntrailer << /Root 1 0 R >>\nstartxref\n0\n%%EOF\n"
PDF_EICAR = b"%PDF-1.4\n<< /Type /Page >>\n" + EICAR + TAIL
PDF_CLEAN = b"%PDF-1.4\n<< /Type /Page >>\nhello" + TAIL


class FakeScanStore(InMemoryPageStore):
    def upload_info(self, key: str) -> tuple[int, str | None, str | None]:
        data = self.uploads[key]
        return len(data), ("THREATS_FOUND" if EICAR in data else "NO_THREATS_FOUND"), "v1"


@pytest.fixture(autouse=True)
def _restore_store():
    old = service.get_store()
    yield
    service._store = old


# promotion-only step: the fake PDF has no text layer, so the digital importer would reject it
VALIDATE_ONLY = {
    "document.validate": JobSpec(
        lambda c: validate_upload(c.document_id, c.message, service.get_store()),
        DocStatus.UPLOADED,
        DocStatus.VALIDATED,
    )
}


def run(data: bytes, registry=REGISTRY) -> tuple[str, StatusRepo, FakeScanStore]:
    store = FakeScanStore()
    store.uploads[KEY] = data
    service.configure(store=store)
    q, st = InMemoryQueue(), StatusRepo()
    q.send(
        json.dumps(
            {
                "type": "document.validate",
                "documentId": "d1",
                "attempt": 1,
                "storageKey": KEY,
                "mime": "application/pdf",
            }
        )
    )
    out = handle(q, q.receive(), st, InMemoryIdempotencyStore(), registry=registry)
    return out, st, store


def test_eicar_rejected_end_to_end_when_gate_on(monkeypatch):
    monkeypatch.setenv("WORKER_REQUIRE_MALWARE_SCAN", "true")
    out, st, store = run(PDF_EICAR)
    assert out == "terminal"
    assert st.get("d1") == DocStatus.FAILED and st.reasons["d1"] == "malware_detected"
    assert store.raw_pages("d1") == []  # never promoted to raw/


def test_clean_upload_still_promoted_when_gate_on(monkeypatch):
    monkeypatch.setenv("WORKER_REQUIRE_MALWARE_SCAN", "true")
    out, _, store = run(PDF_CLEAN, VALIDATE_ONLY)
    assert out == "done" and store.raw_pages("d1") == [PDF_CLEAN]


def test_gate_is_off_unless_env_is_exactly_true(monkeypatch):
    """Documented fail-open default (review F1): staging/prod must set the env, see the next test."""
    for value in (None, "", "1", "TRUE", "yes"):
        if value is None:
            monkeypatch.delenv("WORKER_REQUIRE_MALWARE_SCAN", raising=False)
        else:
            monkeypatch.setenv("WORKER_REQUIRE_MALWARE_SCAN", value)
        out, _, store = run(PDF_EICAR, VALIDATE_ONLY)
        assert out == "done" and store.raw_pages("d1"), value  # gate off: the scan tag is ignored


@pytest.mark.parametrize("env", ["staging", "prod"])
def test_deployed_worker_envs_turn_the_gate_on(env):
    tf = Path(__file__).resolve().parents[3] / "infra/terraform/envs" / env / "services.tf"
    assert 'WORKER_REQUIRE_MALWARE_SCAN = "true"' in tf.read_text()
