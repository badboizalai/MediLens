"""S21-T209: synthetic DICOM edge cases through merged code: ZIP -> extract_ct_zip -> deidentify."""

import io
import zipfile

import pytest
import synthetic_ct as sc
from medilens_worker.imaging.deid import DeidRejected, Reason, deidentify
from medilens_worker.imaging.series import SeriesError, read_ct_series
from medilens_worker.intake.ct_zip import CtZipRejected, extract_ct_zip
from pydicom import dcmread

SALT = b"test-salt-not-a-secret"


def run(slices, tmp_path):
    out = tmp_path / "x"
    out.mkdir(parents=True)
    return [dcmread(p) for p in extract_ct_zip(sc.to_zip(slices), out)]


def test_deid_leaves_no_identifier_bytes(tmp_path):
    for ds in run(sc.series(3), tmp_path):
        raw = sc.serialize(deidentify(ds, SALT, strict=False))
        assert not [i for i in sc.IDENTIFIERS if i.encode() in raw]


@pytest.mark.parametrize(
    "builder", [sc.shuffled, sc.reversed_normal, sc.duplicate_slice, sc.missing_slice]
)
def test_odd_series_still_deidentify_clean(builder, tmp_path):
    # intake/de-id are order-agnostic; ordering assertions are pending below
    for ds in run(builder(), tmp_path):
        raw = sc.serialize(deidentify(ds, SALT, strict=False))
        assert b"FAKE-NESTED" not in raw
        assert b"FAKE-PRIVATE" not in raw


def test_strict_default_holds_clean_slice_for_review_until_ocr_exists(tmp_path):
    (ds,) = run(sc.series(1), tmp_path)
    with pytest.raises(DeidRejected) as e:
        deidentify(ds, SALT)
    assert (e.value.action, e.value.reason) == ("review", Reason.OCR_NOT_CHECKED)


def test_burned_in_yes_rejected(tmp_path):
    (ds,) = run(sc.series(1, burned_in="YES"), tmp_path)
    with pytest.raises(DeidRejected) as e:
        deidentify(ds, SALT, strict=False)
    assert (e.value.action, e.value.reason) == ("reject", Reason.BURNED_IN_YES)


def test_burned_in_missing_not_passed(tmp_path):
    (ds,) = run(sc.series(1, burned_in=None), tmp_path)
    with pytest.raises(DeidRejected) as e:
        deidentify(ds, SALT, strict=False)
    assert e.value.reason is Reason.BURNED_IN_UNKNOWN


def test_non_ct_modality_survives_intake(tmp_path):
    (ds,) = run(sc.series(1, modality="MR"), tmp_path)
    assert ds.Modality == "MR"  # intake does not filter; the series reader rejects it


def test_mixed_series_in_one_zip_keeps_both_series(tmp_path):
    assert len({ds.SeriesInstanceUID for ds in run(sc.mixed_series(), tmp_path)}) == 2


def test_huge_header_does_not_inflate(tmp_path):
    (ds,) = run([sc.huge_count_header()], tmp_path)
    assert len(ds.PixelData) == 4
    deidentify(ds, SALT, strict=False)


def test_flag_off_refused(tmp_path, monkeypatch):
    monkeypatch.setenv("WORKER_CT_ENABLED", "false")
    with pytest.raises(CtZipRejected) as e:
        extract_ct_zip(sc.to_zip(sc.series(1)), tmp_path)
    assert e.value.reason == "ct_disabled"
    (ds,) = sc.series(1)
    with pytest.raises(DeidRejected) as d:
        deidentify(ds, SALT, env={})
    assert d.value.reason is Reason.CT_DISABLED


def _zip_with(name: str, data: bytes = b"x") -> io.BytesIO:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(name, data)
    buf.seek(0)
    return buf


@pytest.mark.parametrize(
    ("name", "reason"),
    [
        ("../evil.dcm", "ct_unsafe_path"),
        ("/abs.dcm", "ct_unsafe_path"),
        ("a\\b.dcm", "ct_unsafe_path"),
        ("inner.zip", "ct_nested_archive"),
    ],
)
def test_malicious_layouts_rejected_and_dest_empty(tmp_path, name, reason):
    with pytest.raises(CtZipRejected) as e:
        extract_ct_zip(_zip_with(name), tmp_path)
    assert e.value.reason == reason
    assert not any(tmp_path.iterdir())


def test_zip_bomb_rejected(tmp_path):
    with pytest.raises(CtZipRejected) as e:
        extract_ct_zip(_zip_with("a.dcm", b"\x00" * 10_000_000), tmp_path)
    assert e.value.reason == "ct_zip_bomb"


def _z_order(dss):
    info = read_ct_series(dss)
    return info, [float(dss[i].ImagePositionPatient[2]) for i in info.ordered_indices]


def test_shuffled_slices_sorted_by_position(tmp_path):
    info, z = _z_order(run(sc.shuffled(), tmp_path))
    assert z == [0.0, 1.0, 2.0, 3.0, 4.0, 5.0]
    assert (info.ordered_by, info.duplicates, info.missing) == ("position", 0, 0)


def test_reversed_normal_keeps_left_right(tmp_path):
    # HZ-031: order follows the slice normal (here -z), never raw z, so L/R is not flipped
    info, z = _z_order(run(sc.reversed_normal(), tmp_path))
    assert z == [3.0, 2.0, 1.0, 0.0]
    assert info.slice_spacing == 1.0


def test_duplicate_and_missing_slices_flagged(tmp_path):
    dup = read_ct_series(run(sc.duplicate_slice(), tmp_path / "d"))
    assert (dup.count, dup.duplicates) == (3, 1)
    gap = read_ct_series(run(sc.missing_slice(), tmp_path / "m"))
    assert (gap.count, gap.missing) == (4, 1)


@pytest.mark.parametrize("builder", [sc.mixed_series, lambda: sc.series(2, modality="MR")])
def test_mixed_series_and_non_ct_selection(builder, tmp_path):
    # HZ-032: the reader refuses; the worker asks the user to pick one CT series
    with pytest.raises(SeriesError):
        read_ct_series(run(builder(), tmp_path))
