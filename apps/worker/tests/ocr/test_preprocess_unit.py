"""Branch-level unit tests for ocr.preprocess. Needs the `ocr` extra (opencv); synthetic images only.

Skipped on the default CI job (`uv sync --all-packages`); runs where the extra is installed,
e.g. `uv run --project apps/worker --extra ocr pytest apps/worker/tests/ocr`.
"""

import pytest

cv2 = pytest.importorskip("cv2")
np = pytest.importorskip("numpy")

from medilens_worker.ocr import preprocess as pp  # noqa: E402
from medilens_worker.ocr.types import RetakeReason  # noqa: E402


def _png(img):
    return cv2.imencode(".png", img)[1].tobytes()


def test_decode_returns_bgr_array_and_none_for_garbage():
    img = np.full((40, 60, 3), 200, np.uint8)
    assert pp.decode(_png(img)).shape == (40, 60, 3)
    assert pp.decode(b"not an image") is None


def test_measure_blank_page_has_no_ink_and_reports_brightness():
    m = pp.measure(np.full((300, 400, 3), 255, np.uint8))
    assert m.ink_ratio == 0 and m.brightness == 255 and m.blur == 0


def test_order_returns_tl_tr_br_bl_for_shuffled_points():
    pts = np.array([[90, 80], [10, 10], [10, 80], [90, 10]], "float32")
    assert pp._order(pts).tolist() == [[10, 10], [90, 10], [90, 80], [10, 80]]


def test_flush_sides_counts_only_sides_with_two_corners_on_the_border():
    quad = np.array([[0, 0], [99, 0], [99, 40], [0, 40]])  # touches left, right, top
    assert pp._flush_sides(quad, 100, 100) == 3
    assert pp._flush_sides(np.array([[20, 20], [80, 20], [80, 80], [20, 80]]), 100, 100) == 0


def test_has_step_false_when_quad_leaves_no_ring_inside_or_outside():
    gray = np.full((100, 100), 128, np.uint8)
    tiny = np.array([[50, 50], [55, 50], [55, 55], [50, 55]])  # erodes away completely
    assert pp._has_step(gray, tiny) is False


def test_has_step_detects_bright_page_on_dark_desk_but_not_flat_frame():
    gray = np.full((200, 200), 40, np.uint8)
    gray[50:150, 50:150] = 230
    quad = np.array([[50, 50], [149, 50], [149, 149], [50, 149]])
    assert pp._has_step(gray, quad) is True
    assert pp._has_step(np.full((200, 200), 128, np.uint8), quad) is False


def test_crop_document_ignores_non_quadrilateral_page():
    img = np.full((600, 800, 3), 30, np.uint8)
    cv2.circle(img, (400, 300), 250, (240, 240, 240), -1)  # approxPolyDP gives many vertices
    assert pp.crop_document(img) is img


def test_crop_document_ignores_quad_with_a_too_short_side():
    # Thin slanted bar: area is enough but one warped side is under 30% of the frame.
    img = np.full((1000, 1000, 3), 30, np.uint8)
    poly = np.array([[100, 100], [900, 100], [900, 330], [100, 330]], np.int32)
    cv2.fillPoly(img, [poly], (240, 240, 240))
    assert pp.crop_document(img) is img


def test_deskew_leaves_blank_and_straight_pages_untouched():
    blank = np.full((300, 300, 3), 255, np.uint8)
    assert pp.deskew(blank) is blank
    straight = blank.copy()
    for y in range(30, 270, 30):
        cv2.putText(straight, "straight text line", (20, y), cv2.FONT_HERSHEY_SIMPLEX, 0.7, 0, 2)
    assert pp.deskew(straight) is straight


def test_deskew_rotates_a_slightly_tilted_page_and_skips_a_large_tilt():
    page = np.full((600, 600, 3), 255, np.uint8)
    for y in range(60, 560, 35):
        cv2.putText(page, "tilted text line here", (40, y), cv2.FONT_HERSHEY_SIMPLEX, 0.8, 0, 2)

    def tilt(deg):
        m = cv2.getRotationMatrix2D((300, 300), deg, 1.0)
        return cv2.warpAffine(page, m, (600, 600), borderValue=(255, 255, 255))

    small = tilt(5)
    fixed = pp.deskew(small)
    assert fixed is not small and fixed.shape == small.shape
    big = tilt(30)
    assert pp.deskew(big) is big  # beyond MAX_DESKEW_DEG: left for the OCR engine


def test_preprocess_page_not_a_document_when_bytes_do_not_decode():
    assert pp.preprocess_page(3, b"junk") == (None, RetakeReason.NOT_A_DOCUMENT)


def test_preprocess_page_raises_when_png_encoding_fails(monkeypatch):
    img = np.full((1000, 800, 3), 255, np.uint8)
    for y in range(60, 980, 36):
        cv2.putText(img, "Line abc XYZ 0123 sharp", (40, y), cv2.FONT_HERSHEY_SIMPLEX, 0.9, 0, 2)
    data = _png(img)
    monkeypatch.setattr(pp.cv2, "imencode", lambda *_a, **_k: (False, None))
    with pytest.raises(RuntimeError, match="encode_failed"):
        pp.preprocess_page(1, data)
