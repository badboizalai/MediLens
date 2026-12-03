import random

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
