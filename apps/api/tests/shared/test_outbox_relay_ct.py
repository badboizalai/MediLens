"""R9-F1: the CtUploaded outbox event becomes a `ct.intake` job with ids and key only."""

from medilens.shared.outbox_relay import _to_job

DOC = "0190a000-0000-7000-8000-000000000001"
KEY = f"quarantine/0190a000-0000-7000-8000-000000000002/{DOC}"


def test_ct_uploaded_maps_to_ct_intake_job() -> None:
    assert _to_job("CtUploaded", {"document_id": DOC, "storage_key": KEY}) == {
        "type": "ct.intake",
        "documentId": DOC,
        "storageKey": KEY,
        "attempt": 1,
    }
