"""run_preprocess / get_engine seams, tested with a stubbed page gate (no cv2 needed)."""

import sys
import types

import pytest
from medilens_worker.ocr import service
from medilens_worker.ocr.engine import FakeOcrEngine
from medilens_worker.ocr.service import InMemoryPageStore, run_ocr, run_preprocess
from medilens_worker.ocr.types import Metrics, PreprocessedPage, RetakeReason, RetakeRequired

M = Metrics(400.0, 150.0, 0.05)


def _stub_gate(monkeypatch, verdicts):
    """verdicts: per page, a RetakeReason (fail) or None (pass)."""
    seen: list[int] = []

    def preprocess_page(n, data):
        seen.append(n)
        r = verdicts[n - 1]
        return (None, r) if r else (PreprocessedPage(n, data, 0.9, M), None)

    mod = types.ModuleType("medilens_worker.ocr.preprocess")
    mod.preprocess_page = preprocess_page
    monkeypatch.setitem(sys.modules, "medilens_worker.ocr.preprocess", mod)
    return seen


def test_no_raw_pages_is_lookup_error(monkeypatch):
    _stub_gate(monkeypatch, [])
    with pytest.raises(LookupError, match="no_pages"):
        run_preprocess("d1", InMemoryPageStore())


def test_first_failing_page_persists_retake_and_stops(monkeypatch):
    seen = _stub_gate(monkeypatch, [None, RetakeReason.BLURRY, RetakeReason.TOO_DARK])
    store = InMemoryPageStore({"d1": [b"a", b"b", b"c"]})
    with pytest.raises(RetakeRequired) as e:
        run_preprocess("d1", store)
    assert (e.value.page, e.value.reason) == (2, "blurry")
    assert store.retakes["d1"] == (2, RetakeReason.BLURRY)
    assert seen == [1, 2]  # page 3 never inspected
    assert store.preprocessed("d1") == []  # no partial result saved


def test_all_pages_pass_are_saved_in_order(monkeypatch):
    _stub_gate(monkeypatch, [None, None])
    store = InMemoryPageStore({"d1": [b"a", b"b"]})
    run_preprocess("d1", store)
    assert [p.page for p in store.preprocessed("d1")] == [1, 2]
    assert "d1" not in store.retakes


def test_run_ocr_extends_visibility_before_each_page():
    store = InMemoryPageStore()
    store.save_preprocessed("d1", [PreprocessedPage(n, b"x", 0.8, M) for n in (1, 2)])
    calls: list[int] = []
    run_ocr("d1", store, FakeOcrEngine(["a", "b"]), calls.append)
    assert calls == [120, 120]
    assert store.ocr_pages("d1")[0].text == "a\nb"


def test_get_engine_fake_is_selected_by_env_and_cached(monkeypatch):
    monkeypatch.setattr(service, "_engine", None)
    monkeypatch.setenv("WORKER_OCR_ENGINE", "fake")
    e = service.get_engine()
    assert isinstance(e, FakeOcrEngine)
    assert service.get_engine() is e
