import io
import random
import struct

import pytest
from medilens_worker.imaging.series import CtDisabledError, SeriesError, read_ct_series
from medilens_worker.imaging.synthetic import make_ct_series


@pytest.fixture
def ct_on(monkeypatch):
    monkeypatch.setenv("WORKER_CT_ENABLED", "true")


def test_flag_off_by_default_refuses(monkeypatch):
    monkeypatch.delenv("WORKER_CT_ENABLED", raising=False)
    with pytest.raises(CtDisabledError):
        read_ct_series(make_ct_series(3))


@pytest.mark.parametrize("reverse", [False, True])
def test_shuffled_input_is_ordered_along_normal(ct_on, reverse):
    series = make_ct_series(8, reverse_normal=reverse)
    shuffled = series[:]
    random.Random(1).shuffle(shuffled)
    info = read_ct_series(shuffled)
    assert info.count == 8
    assert info.ordered_by == "position"
    assert info.slice_spacing == pytest.approx(2.0)
    assert info.pixel_spacing == (0.8, 0.8)
    assert info.slice_thickness == 2.0
    assert (info.missing, info.duplicates, info.uniform_spacing) == (0, 0, True)
    # slices are generated at increasing offset along their own normal, so the
    # projection order matches generation order whichever way the normal points
    assert list(info.ordered_sop_uids) == [d.SOPInstanceUID for d in series]


def test_duplicate_slice_detected(ct_on):
    s = make_ct_series(4)
    info = read_ct_series([*s, s[1]])
    assert (info.count, info.duplicates) == (4, 1)


def test_missing_slice_detected(ct_on):
    s = make_ct_series(6)
    info = read_ct_series(s[:2] + s[3:])
    assert (info.count, info.missing) == (5, 1)
    assert info.uniform_spacing


def test_inconsistent_spacing_flagged(ct_on):
    s = make_ct_series(4)
    s[2].ImagePositionPatient = [0, 0, 4.9]  # off the 2.0 grid
    assert not read_ct_series(s).uniform_spacing


def test_instance_number_fallback(ct_on):
    s = make_ct_series(3)
    for d in s:
        del d.ImagePositionPatient
    info = read_ct_series(list(reversed(s)))
    assert info.ordered_by == "instance_number"
    assert list(info.ordered_sop_uids) == [d.SOPInstanceUID for d in s]


def test_mixed_series_rejected(ct_on):
    with pytest.raises(SeriesError, match="mixed"):
        read_ct_series(make_ct_series(2) + make_ct_series(2))


def test_non_ct_rejected(ct_on):
    with pytest.raises(SeriesError, match="not a CT"):
        read_ct_series(make_ct_series(2, modality="MR"))


def test_slice_limit(ct_on):
    with pytest.raises(SeriesError, match="too many"):
        read_ct_series(make_ct_series(3), max_slices=2)


def test_reads_files_without_pixels(ct_on, tmp_path):
    paths = []
    for i, d in enumerate(make_ct_series(3)):
        p = tmp_path / f"{i}.dcm"
        d.save_as(p, enforce_file_format=True)
        paths.append(p)
    assert read_ct_series(paths).count == 3


def test_mixed_orientation_rejected_not_dropped(ct_on):
    s = make_ct_series(4)
    s[2].ImageOrientationPatient = [0, 1, 0, 0, 0, -1]
    with pytest.raises(SeriesError):
        read_ct_series(s)


def test_ordered_indices_map_back_to_inputs(ct_on):
    s = make_ct_series(5)
    shuffled = random.Random(1).sample(s, len(s))
    info = read_ct_series(shuffled)
    assert [shuffled[i].SOPInstanceUID for i in info.ordered_indices] == [
        d.SOPInstanceUID for d in s
    ]


def test_garbage_bytes_raise_series_error(ct_on, tmp_path):
    f = tmp_path / "x.dcm"
    f.write_bytes(b"not dicom at all" * 50)
    with pytest.raises(SeriesError) as e:
        read_ct_series([f])
    assert "not dicom" not in str(e.value)


@pytest.mark.parametrize("tag", ["PixelSpacing", "Rows", "SOPInstanceUID"])
def test_missing_required_tag_raises_series_error(ct_on, tag):
    s = make_ct_series(3)
    delattr(s[1], tag)
    with pytest.raises(SeriesError):
        read_ct_series(s)


def test_missing_instance_number_in_fallback_raises_series_error(ct_on):
    s = make_ct_series(3)
    for d in s:
        del d.ImagePositionPatient
    del s[1].InstanceNumber
    with pytest.raises(SeriesError):
        read_ct_series(s)


def _slice_bytes() -> bytes:
    p = make_ct_series(1)[0]
    buf = io.BytesIO()
    p.save_as(buf, enforce_file_format=True)
    return buf.getvalue()


@pytest.mark.parametrize("keep", [141, 152, 300])
def test_truncated_file_raises_series_error(ct_on, tmp_path, keep):
    # 141/152 hit pydicom's BytesLengthException / struct.error on lazy element parsing
    f = tmp_path / "t.dcm"
    f.write_bytes(_slice_bytes()[:keep])
    with pytest.raises(SeriesError) as e:
        read_ct_series([f])
    assert "Nguyen" not in str(e.value)  # no file content in the message


def test_corrupt_element_length_raises_series_error(ct_on, tmp_path):
    raw = _slice_bytes()
    i = raw.find(b"\x28\x00\x30\x00DS")  # PixelSpacing, explicit VR: 2-byte length follows
    f = tmp_path / "c.dcm"
    f.write_bytes(raw[: i + 6] + struct.pack("<H", 0xFFF0) + raw[i + 8 :])
    with pytest.raises(SeriesError):
        read_ct_series([f])


@pytest.mark.parametrize(
    "ts",
    [b"1.2.840.10008.1.2.5\x00", b"1.2.3.4.5.6.7.8.9.10"],  # RLE (compressed), unknown/private
)
def test_unsupported_transfer_syntax_raises_series_error(ct_on, tmp_path, ts):
    raw = _slice_bytes().replace(b"1.2.840.10008.1.2.1\x00", ts, 1)
    f = tmp_path / "ts.dcm"
    f.write_bytes(raw)
    with pytest.raises(SeriesError, match="transfer syntax"):
        read_ct_series([f])
