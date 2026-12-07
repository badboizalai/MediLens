"""PaddleVietOcrEngine with fake paddleocr/vietocr modules: no OCR extra, no model download."""

import io
import struct
import sys
import types

import pytest
from medilens_worker.ocr.adapters import EngineUnavailable, PaddleVietOcrEngine
from medilens_worker.ocr.types import Metrics
from PIL import Image


def _png(w=20, h=20) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (w, h), "white").save(buf, "PNG")
    return buf.getvalue()


class _Det:
    def __init__(self, polys):
        self.polys, self.calls = polys, []

    def ocr(self, arr, rec, cls):
        self.calls.append((arr.shape, rec, cls))
        return [self.polys]


class _Rec:
    def __init__(self):
        self.sizes = []

    def predict(self, crop):
        self.sizes.append(crop.size)
        return f"t{len(self.sizes)}"


def _fake_modules(monkeypatch, *, boom=False):
    made = {}
    for v in ("VIETOCR_CONFIG", "VIETOCR_WEIGHTS"):  # CI sets these; tests must not inherit them
        monkeypatch.delenv(v, raising=False)

    def paddle_ocr(**kw):
        if boom:
            raise OSError("no weights")
        made["paddle"] = kw
        return _Det([])

    cfg = {"predictor": {}, "cnn": {}}
    cfg_cls = types.SimpleNamespace(load_config_from_name=lambda n: made.setdefault("cfg", cfg))
    mods = {
        "paddleocr": types.SimpleNamespace(PaddleOCR=paddle_ocr),
        "vietocr": types.ModuleType("vietocr"),
        "vietocr.tool": types.ModuleType("vietocr.tool"),
        "vietocr.tool.config": types.SimpleNamespace(Cfg=cfg_cls),
        "vietocr.tool.predictor": types.SimpleNamespace(
            Predictor=lambda c: made.setdefault("p", c)
        ),
    }
    for k, v in mods.items():
        monkeypatch.setitem(sys.modules, k, v)
    return made


def test_load_configures_cpu_without_pretrained_or_beam(monkeypatch):
    made = _fake_modules(monkeypatch)
    e = PaddleVietOcrEngine()
    e.load()
    assert made["paddle"]["lang"] == "vi" and made["paddle"]["use_angle_cls"] is False
    assert made["cfg"]["device"] == "cpu"
    assert made["cfg"]["predictor"]["beamsearch"] is False
    assert made["cfg"]["cnn"]["pretrained"] is False
    assert e._rec is made["p"]


def test_load_uses_baked_config_file_when_env_set(monkeypatch):
    made = _fake_modules(monkeypatch)
    cfg = made.setdefault("cfg", {"predictor": {}, "cnn": {}})
    sys.modules["vietocr.tool.config"].Cfg.load_config_from_file = lambda f: (
        made.setdefault("file", f) and cfg
    )
    monkeypatch.setenv("VIETOCR_CONFIG", "/opt/models/x.yml")
    PaddleVietOcrEngine().load()
    assert made["file"] == "/opt/models/x.yml" and made["cfg"]["device"] == "cpu"


def test_load_points_vietocr_at_local_weights_when_env_set(monkeypatch):
    made = _fake_modules(monkeypatch)
    monkeypatch.setenv("VIETOCR_WEIGHTS", "/cache/w.pth")
    PaddleVietOcrEngine().load()
    assert made["cfg"]["weights"] == "/cache/w.pth"


def test_load_failure_is_engine_unavailable_with_type_only(monkeypatch):
    _fake_modules(monkeypatch, boom=True)
    with pytest.raises(EngineUnavailable, match="^OSError$"):
        PaddleVietOcrEngine().load()


def test_load_missing_extra_is_engine_unavailable(monkeypatch):
    monkeypatch.setitem(sys.modules, "paddleocr", None)  # import raises ImportError
    with pytest.raises(EngineUnavailable, match="Error"):
        PaddleVietOcrEngine().load()


def test_recognize_rejects_oversized_image_before_loading(monkeypatch):
    e = PaddleVietOcrEngine()
    monkeypatch.setattr(e, "load", lambda: pytest.fail("must not load/decode"))
    huge = b"\x89PNG\r\n\x1a\n" + b"\0\0\0\rIHDR" + struct.pack(">II", 10_000, 10_000) + b"\0" * 8
    with pytest.raises(ValueError, match="image_too_large"):
        e.recognize(huge)


def test_recognize_rejects_unreadable_header():
    with pytest.raises(ValueError, match="image_too_large"):
        PaddleVietOcrEngine().recognize(b"not an image")


def test_recognize_orders_boxes_and_clamps_padding():
    e = PaddleVietOcrEngine()
    e._rec = _Rec()
    e._det = _Det(
        [
            [[10, 12], [18, 12], [18, 16], [10, 16]],  # lower line
            [[1, 1], [8, 1], [8, 4], [1, 4]],  # top line, padding clamped at 0
        ]
    )
    boxes = e.recognize(_png())
    assert [(b.x0, b.y0, b.x1, b.y1) for b in boxes] == [(0, 0, 10, 6), (8, 10, 20, 18)]
    assert e._det.calls == [((20, 20, 3), False, False)]
    assert sorted(b.text for b in boxes) == ["t1", "t2"]


def test_recognize_no_detections_returns_empty():
    e = PaddleVietOcrEngine()
    e._rec, e._det = _Rec(), types.SimpleNamespace(ocr=lambda *a, **k: [None])
    assert e.recognize(_png()) == []


def test_recognize_lazy_loads_when_unloaded(monkeypatch):
    made = _fake_modules(monkeypatch)
    e = PaddleVietOcrEngine()
    assert e.recognize(_png()) == []
    assert "paddle" in made and e._det is not None


def test_gate_routes_unclip_by_page_quality():
    from medilens_worker.ocr.gate import (
        CLEAN_MIN_QUALITY,
        UNCLIP_CLEAN,
        UNCLIP_DEFAULT,
        unclip_ratio,
    )

    assert unclip_ratio(CLEAN_MIN_QUALITY, gated=True) == UNCLIP_CLEAN == 2.0
    assert unclip_ratio(CLEAN_MIN_QUALITY - 0.01, gated=True) == UNCLIP_DEFAULT == 1.5
    assert unclip_ratio(1.0, gated=False) == UNCLIP_DEFAULT  # flag off: never 2.0


def _gated_engine(monkeypatch, quality):
    made = _fake_modules(monkeypatch)
    e = PaddleVietOcrEngine(gated_unclip=True)
    e._metrics_of = lambda img: Metrics(quality * 200, 140.0, 0.05, residual=7.0)
    e.load()
    return e, made


def test_gated_clean_page_uses_unclip_2_detector(monkeypatch):
    e, made = _gated_engine(monkeypatch, 0.78)
    e._det, e._det_clean = _Det([]), _Det([])
    e.recognize(_png())
    assert not e._det.calls and len(e._det_clean.calls) == 1


def test_gated_degraded_page_keeps_default_detector(monkeypatch):
    e, made = _gated_engine(monkeypatch, 0.33)
    e._det, e._det_clean = _Det([]), _Det([])
    e.recognize(_png())
    assert len(e._det.calls) == 1 and not e._det_clean.calls


def test_load_builds_second_detector_only_when_gated(monkeypatch):
    made = _fake_modules(monkeypatch)
    PaddleVietOcrEngine().load()
    assert "det_db_unclip_ratio" not in made["paddle"]
    made.clear()
    _fake_modules(monkeypatch)
    e = PaddleVietOcrEngine(gated_unclip=True)
    e.load()
    assert e._det_clean is not None


def test_unclip_skips_pages_with_low_residual():
    from medilens_worker.ocr.gate import MIN_RESIDUAL, unclip_ratio

    assert unclip_ratio(0.8, gated=True, residual=MIN_RESIDUAL) == 2.0
    assert unclip_ratio(0.8, gated=True, residual=MIN_RESIDUAL - 0.1) == 1.5
    assert unclip_ratio(0.8, gated=True) == 2.0  # residual unknown: quality decides alone
    assert unclip_ratio(0.8, gated=False, residual=99.0) == 1.5


def test_quality_gate_and_score_ignore_residual():
    from medilens_worker.ocr.gate import decide, quality_score
    from medilens_worker.ocr.types import Metrics

    a, b = Metrics(400.0, 150.0, 0.05, residual=0.0), Metrics(400.0, 150.0, 0.05, residual=9.0)
    assert decide(a) is decide(b) is None and quality_score(a) == quality_score(b)


def test_gated_softened_page_keeps_default_detector(monkeypatch):
    e, _ = _gated_engine(monkeypatch, 0.78)
    e._metrics_of = lambda img: Metrics(
        400.0, 140.0, 0.05, residual=3.0
    )  # sharp by blur, soft by residual
    e._det, e._det_clean = _Det([]), _Det([])
    e.recognize(_png())
    assert len(e._det.calls) == 1 and not e._det_clean.calls
