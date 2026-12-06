"""Property-based fuzz of the DICOM series reader and de-identification (R13-01).

Fail closed: SeriesError / DeidRejected only, never another exception; de-identified output never
carries the identifying sentinel. Synthetic data only; derandomize=True, modest max_examples.
"""

import io
import tempfile
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from medilens_worker.imaging.deid import (
    BASIC_PROFILE,
    SAFE_KEEP,
    DeidRejected,
    deidentify,
)
from medilens_worker.imaging.series import SeriesError, SeriesInfo, read_ct_series
from medilens_worker.imaging.synthetic import make_ct_series, make_ct_slice
from pydicom.datadict import dictionary_VR, keyword_dict
from pydicom.dataset import Dataset
from pydicom.sequence import Sequence
from pydicom.uid import generate_uid

FUZZ = settings(derandomize=True, max_examples=120, deadline=None)
SENTINEL = "ZZFAKEIDZZ"
SALT = b"fuzz-salt-not-a-secret"
ON = {"WORKER_CT_ENABLED": "true"}


@pytest.fixture(autouse=True)
def _ct_on(monkeypatch):
    monkeypatch.setenv("WORKER_CT_ENABLED", "true")


def dcm_bytes(ds: Dataset) -> bytes:
    buf = io.BytesIO()
    ds.save_as(buf, enforce_file_format=True)
    return buf.getvalue()


GOOD = dcm_bytes(make_ct_slice(generate_uid(), 0))


def read_files(blobs: list[bytes]) -> SeriesInfo | SeriesError:
    with tempfile.TemporaryDirectory() as t:
        paths = []
        for i, b in enumerate(blobs):
            p = Path(t, f"{i}.dcm")
            p.write_bytes(b)
            paths.append(p)
        try:
            return read_ct_series(paths)
        except SeriesError as e:
            return e


@FUZZ
@given(st.lists(st.binary(max_size=600), min_size=1, max_size=3))
def test_random_bytes_as_files_fail_closed(blobs):
    read_files(blobs)


@FUZZ
@given(
    st.integers(0, len(GOOD)),
    st.lists(st.tuples(st.integers(0, len(GOOD) - 1), st.integers(0, 255)), max_size=6),
)
def test_truncated_and_bit_flipped_slice_fails_closed(cut, flips):
    data = bytearray(GOOD)
    for i, v in flips:
        data[i] = v
    read_files([bytes(data[:cut])])


WEIRD = st.one_of(
    st.none(),
    st.integers(-(2**40), 2**40),
    st.floats(allow_nan=True, allow_infinity=True),
    st.text(max_size=8),
    st.lists(
        st.one_of(
            st.integers(-5, 5), st.floats(allow_nan=True, allow_infinity=True), st.text(max_size=3)
        ),
        max_size=7,
    ),
)
FIELDS = [
    "Rows",
    "Columns",
    "PixelSpacing",
    "ImageOrientationPatient",
    "ImagePositionPatient",
    "InstanceNumber",
    "SliceThickness",
    "SOPInstanceUID",
    "SeriesInstanceUID",
    "Modality",
]


@FUZZ
@given(
    st.lists(st.tuples(st.integers(0, 3), st.sampled_from(FIELDS), WEIRD), min_size=1, max_size=6),
    st.booleans(),
)
def test_weird_attribute_values_fail_closed(mutations, drop_positions):
    series = make_ct_series(4)
    for idx, field, value in mutations:
        try:
            setattr(series[idx], field, value)
        except (TypeError, ValueError, OverflowError):
            continue  # pydicom refused the value: nothing to feed the reader
    if drop_positions:
        for ds in series:
            del ds.ImagePositionPatient
    try:
        read_ct_series(series)
    except SeriesError:
        pass


@FUZZ
@given(st.integers(0, 2500))
def test_slice_count_cap_is_enforced(extra):
    series = make_ct_series(1)
    with pytest.raises(SeriesError):
        read_ct_series(series * (2000 + 1 + extra % 5))


# --- de-identification -------------------------------------------------------------------------

TEXT_VRS = ("PN", "LO", "SH", "ST", "LT", "UT", "DA", "TM", "AE")
IDENTIFYING = sorted(
    kw
    for kw, tag in keyword_dict.items()
    if kw not in SAFE_KEEP
    and BASIC_PROFILE.get(kw) != "K"
    and dictionary_VR(tag) in TEXT_VRS
    and (tag >> 16) not in (0x0002, 0x0004, 0x0008)  # 0008 holds study/series tags the viewer keeps
)


def sentinel_value(vr: str) -> str:
    return {"DA": "19000101", "TM": "101010", "AE": "FAKEAE"}.get(vr, SENTINEL)


@FUZZ
@given(
    st.lists(st.sampled_from(IDENTIFYING), min_size=1, max_size=12, unique=True),
    st.booleans(),
    st.booleans(),
)
def test_identifying_text_never_survives(keywords, nested, private):
    ds = make_ct_slice(generate_uid(), 0)
    ds.BurnedInAnnotation = "NO"
    item = Dataset()
    for kw in keywords:
        vr = dictionary_VR(keyword_dict[kw])
        v = sentinel_value(vr)
        setattr(ds, kw, v)
        setattr(item, kw, v)
    if nested:
        ds.OtherPatientIDsSequence = Sequence([item])
        ds.ReferencedImageSequence = Sequence([item])
    if private:
        ds.private_block(0x0009, "FAKE", create=True).add_new(0x01, "LO", SENTINEL)
    out = deidentify(ds, SALT, strict=False, env=ON)
    blob = dcm_bytes(out)
    # sentinel text must be gone; dates/times only need to differ from the planted value
    assert SENTINEL.encode() not in blob
    for kw in keywords:
        if dictionary_VR(keyword_dict[kw]) == "DA" and kw in out:
            assert out[kw].value != "19000101"


@FUZZ
@given(st.binary(max_size=400), st.sampled_from(["YES", "NO", "", "yes", "MAYBE", "\x00", "Ｙ"]))
def test_deid_rejects_or_cleans_never_raises_other(extra, flag):
    ds = make_ct_slice(generate_uid(), 0)
    ds.BurnedInAnnotation = flag
    ds.add_new(0x00091001, "UN", extra)
    ds.add_new(0x60000010, "US", 4)
    try:
        out = deidentify(ds, SALT, strict=False, env=ON)
    except DeidRejected as e:
        assert e.action in ("reject", "review")
        return
    assert 0x00091001 not in out and 0x60000010 not in out
    assert out.PatientIdentityRemoved == "YES"
