"""PaddleVietOcrEngine with fake paddleocr/vietocr modules: no OCR extra, no model download."""

import io
import struct
import sys
import types

import pytest
from medilens_worker.ocr.adapters import EngineUnavailable, PaddleVietOcrEngine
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
