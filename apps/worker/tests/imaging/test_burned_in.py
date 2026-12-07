"""Burned-in text OCR on pixel data (R10-01). Synthetic slices only; fake engines for decisions."""

import io
import time

import numpy as np
import pytest
from medilens_worker.imaging.burned_in import MIN_TEXT_CONFIDENCE, PixelBurnedInOcr, render_8bit
from medilens_worker.imaging.deid import Reason, check_burned_in
from medilens_worker.imaging.synthetic import make_ct_slice
from medilens_worker.ocr.types import OcrBox
from PIL import Image, ImageDraw, ImageFont
from pydicom.uid import generate_uid

FAKE_TEXT = "NGUYEN VAN TEST 19000101"


def ct_slice(pixels: np.ndarray, *, photometric: str = "MONOCHROME2", intercept: float = 0):
    ds = make_ct_slice(generate_uid(), 0, size=pixels.shape[0])
    ds.BurnedInAnnotation, ds.ImageType = "NO", ["ORIGINAL", "PRIMARY", "AXIAL"]
    ds.PhotometricInterpretation = photometric
    ds.RescaleSlope, ds.RescaleIntercept = 1, intercept
    ds.PixelData = pixels.astype("<u2").tobytes()
    return ds


def body(size: int = 128) -> np.ndarray:
    """Air (0) around a soft-tissue disc (1064 -> ~40 HU with intercept -1024)."""
    yy, xx = np.mgrid[:size, :size]
    return np.where((yy - size / 2) ** 2 + (xx - size / 2) ** 2 < (size / 3) ** 2, 1064, 0)


def with_text(pixels: np.ndarray) -> np.ndarray:
    img = Image.fromarray(np.zeros(pixels.shape, np.uint8))
    ImageDraw.Draw(img).text((2, 2), FAKE_TEXT, fill=255)
    out = pixels.copy()
    out[np.asarray(img) > 0] = 4095  # burned in at the top of the stored range
    return out


class InkEngine:
    """Fake text engine: one box per image whose top band has white ink. Records what it saw."""

    name = "fake-ink"

    def __init__(self, confidence: float | None = 0.9) -> None:
        self.confidence, self.seen = confidence, []

    def recognize(self, image: bytes) -> list[OcrBox]:
        arr = np.asarray(Image.open(io.BytesIO(image)).convert("L"))
        self.seen.append(arr)
        return [OcrBox(FAKE_TEXT, 0, 0, 10, 10, self.confidence)] if arr[:12].max() > 200 else []


class Raises:
    name = "boom"

    def recognize(self, image: bytes) -> list[OcrBox]:
        raise RuntimeError(FAKE_TEXT)


class Returns:
    name = "odd"

    def __init__(self, value) -> None:
        self.value = value

    def recognize(self, image: bytes):
        return self.value


class Slow:
    name = "slow"

    def recognize(self, image: bytes) -> list[OcrBox]:
        time.sleep(1)
        return []


def test_text_found_rejects_slice():
    ocr = PixelBurnedInOcr(InkEngine())
    assert ocr.check(ct_slice(with_text(body()), intercept=-1024)) == "text_found"
    assert check_burned_in(ct_slice(with_text(body())), ocr) == ("reject", Reason.OCR_TEXT_FOUND)


def test_clean_slice_passes_only_after_engine_ran_on_pixels():
    engine = InkEngine()
    ocr = PixelBurnedInOcr(engine)
    assert check_burned_in(ct_slice(body(), intercept=-1024), ocr) == ("pass", None)
    assert len(engine.seen) == 1 and engine.seen[0].shape == (128, 128)


def test_low_confidence_box_is_clean_and_unknown_confidence_counts_as_text():
    low = InkEngine(confidence=MIN_TEXT_CONFIDENCE - 0.01)
    assert PixelBurnedInOcr(low).check(ct_slice(with_text(body()))) == "clean"
    unknown = InkEngine(confidence=None)  # PaddleVietOcrEngine gives no score: fail closed
    assert PixelBurnedInOcr(unknown).check(ct_slice(with_text(body()))) == "text_found"


@pytest.mark.parametrize(
    "engine",
    [Raises(), Returns(None), Returns("text"), Returns([("x", 0.9)]), Slow()],
    ids=["raises", "none", "str", "not-ocrbox", "timeout"],
)
def test_engine_failure_is_not_checked_and_strict_deid_rejects(engine):
    ocr = PixelBurnedInOcr(engine, timeout_s=0.2)
    assert ocr.check(ct_slice(body())) == "not_checked"
    assert check_burned_in(ct_slice(body()), ocr) == ("review", Reason.OCR_NOT_CHECKED)


def test_nan_confidence_is_not_checked():
    assert PixelBurnedInOcr(InkEngine(float("nan"))).check(ct_slice(with_text(body()))) == (
        "not_checked"
    )


def test_missing_or_unreadable_pixel_data_is_not_checked():
    engine = InkEngine()
    ds = ct_slice(body())
    del ds.PixelData
    assert PixelBurnedInOcr(engine).check(ds) == "not_checked"
    ds = ct_slice(body())
    ds.PixelData = b"\x00\x01"  # truncated
    assert PixelBurnedInOcr(engine).check(ds) == "not_checked"
    assert engine.seen == []


def test_engine_import_error_is_not_checked(monkeypatch):
    import builtins

    real = builtins.__import__

    def no_paddle(name, *a, **kw):
        if name.startswith(("paddleocr", "vietocr")):
            raise ImportError(name)
        return real(name, *a, **kw)

    monkeypatch.setattr(builtins, "__import__", no_paddle)
    assert PixelBurnedInOcr().check(ct_slice(body())) == "not_checked"  # default engine


def test_no_text_or_message_leaks_into_logs(caplog):
    caplog.set_level("DEBUG")
    PixelBurnedInOcr(Raises()).check(ct_slice(body()))
    PixelBurnedInOcr(InkEngine()).check(ct_slice(with_text(body())))
    assert FAKE_TEXT not in caplog.text


def test_burned_in_yes_still_rejects_without_ocr():
    engine = InkEngine()
    ds = ct_slice(with_text(body()))
    ds.BurnedInAnnotation = "YES"
    assert check_burned_in(ds, PixelBurnedInOcr(engine)) == ("reject", Reason.BURNED_IN_YES)
    assert engine.seen == []


def test_render_applies_rescale_and_full_range_window():
    px = np.zeros((4, 4), np.uint16)
    px[0, 0], px[1, 1] = 4095, 2048
    out = render_8bit(ct_slice(px, intercept=-1024))
    assert out.dtype == np.uint8 and out.shape == (4, 4)
    assert out[0, 0] == 255 and out[3, 3] == 0 and 120 < out[1, 1] < 135


def test_render_inverts_monochrome1():
    px = np.zeros((4, 4), np.uint16)
    px[0, 0] = 4095
    out = render_8bit(ct_slice(px, photometric="MONOCHROME1"))
    assert out[0, 0] == 0 and out[3, 3] == 255


def test_render_flat_image_is_black():
    assert render_8bit(ct_slice(np.full((4, 4), 7, np.uint16))).max() == 0


def test_real_paddleocr_finds_burned_in_text():
    pytest.importorskip("paddleocr")
    pytest.importorskip("vietocr")
    img = Image.new("L", (512, 512))
    ImageDraw.Draw(img).text((20, 20), FAKE_TEXT, fill=255, font=ImageFont.load_default(size=28))
    px = body(512)
    px[np.asarray(img) > 0] = 4095
    assert PixelBurnedInOcr().check(ct_slice(px, intercept=-1024)) == "text_found"


@pytest.mark.parametrize("text_value", [1700, 2300])  # R50: text a modest step off a mid-grey field
def test_real_paddleocr_finds_mid_grey_burned_in_text(text_value):
    pytest.importorskip("paddleocr")
    pytest.importorskip("vietocr")
    img = Image.new("L", (512, 512))
    ImageDraw.Draw(img).text((20, 20), FAKE_TEXT, fill=255, font=ImageFont.load_default(size=28))
    px = np.full((512, 512), 2048)  # ~1024 HU field: mid-range, not air
    px[np.asarray(img) > 0] = text_value
    px[0, 0], px[500, 500] = 0, 4095  # outliers pin the full-range window (hardest case)
    assert PixelBurnedInOcr().check(ct_slice(px, intercept=-1024)) == "text_found"
