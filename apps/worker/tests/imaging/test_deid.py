"""DICOM de-identification (PS3.15 Basic profile) on synthetic, obviously fake datasets."""

from io import BytesIO

import pytest
from medilens_worker.imaging.deid import (
    BASIC_PROFILE,
    DeidRejected,
    Reason,
    StubOcr,
    check_burned_in,
    deidentify,
)
from pydicom.datadict import keyword_dict
from pydicom.dataset import Dataset, FileMetaDataset
from pydicom.sequence import Sequence
from pydicom.uid import CTImageStorage, ExplicitVRLittleEndian, generate_uid

NAME, BIRTH = "Nguyen Van Test", "19000101"
SALT = b"test-salt-not-a-secret"
ON = {"WORKER_CT_ENABLED": "true"}


def make_slice(study_uid: str, series_uid: str, ref_uid: str | None = None) -> Dataset:
    ds = Dataset()
    ds.file_meta = FileMetaDataset()
    ds.file_meta.TransferSyntaxUID = ExplicitVRLittleEndian
    ds.file_meta.MediaStorageSOPClassUID = CTImageStorage
    sop = generate_uid()
    ds.file_meta.MediaStorageSOPInstanceUID = sop
    ds.SOPClassUID, ds.SOPInstanceUID = CTImageStorage, sop
    ds.StudyInstanceUID, ds.SeriesInstanceUID = study_uid, series_uid
    ds.FrameOfReferenceUID = study_uid[:-1] + "9"
    ds.Modality, ds.ImageType, ds.BurnedInAnnotation = "CT", ["ORIGINAL", "PRIMARY", "AXIAL"], "NO"
    ds.PatientName, ds.PatientID, ds.PatientBirthDate, ds.PatientSex = NAME, "FAKE-001", BIRTH, "O"
    ds.OtherPatientIDs, ds.PatientAddress = "FAKE-OTHER", f"1 {NAME} Street"
    ds.PatientTelephoneNumbers = "0000000000"
    ds.InstitutionName, ds.InstitutionAddress = f"{NAME} Clinic", "Fake Road"
    ds.ReferringPhysicianName = ds.PerformingPhysicianName = ds.OperatorsName = NAME
    ds.AccessionNumber, ds.StudyID, ds.DeviceSerialNumber = "ACC-FAKE", "STUDY-FAKE", "SN-FAKE"
    ds.StationName, ds.StudyDescription, ds.SeriesDescription = "FAKE-ST", NAME, NAME
    ds.StudyDate = ds.SeriesDate = ds.AcquisitionDate = ds.ContentDate = BIRTH
    ds.StudyTime = ds.SeriesTime = "101010"
    ds.OtherPatientIDsSequence = Sequence([Dataset()])
    ds.OtherPatientIDsSequence[0].PatientID = NAME
    if ref_uid:
        ds.ReferencedImageSequence = Sequence([Dataset()])
        ds.ReferencedImageSequence[0].ReferencedSOPClassUID = CTImageStorage
        ds.ReferencedImageSequence[0].ReferencedSOPInstanceUID = ref_uid
    ds.private_block(0x0009, "FAKE VENDOR", create=True).add_new(0x01, "LO", NAME)
    ds.add_new(0x60000022, "LO", NAME)  # overlay description
    ds.add_new(0x50000022, "LO", NAME)  # retired curve description
    return ds


def study(n: int = 3) -> list[Dataset]:
    study_uid, series_uid = generate_uid(), generate_uid()
    first = make_slice(study_uid, series_uid)
    return [first] + [make_slice(study_uid, series_uid, first.SOPInstanceUID) for _ in range(n - 1)]


def serialize(ds: Dataset) -> bytes:
    buf = BytesIO()
    ds.save_as(buf, enforce_file_format=True)
    return buf.getvalue()


def test_profile_table_uses_only_known_keywords_and_actions():
    assert set(BASIC_PROFILE.values()) <= set("DZXKCU")
    assert all(kw in keyword_dict for kw in BASIC_PROFILE)


def test_identifying_tags_removed_or_blanked_and_flags_set():
    src = study(1)[0]
    out = deidentify(src, SALT, strict=False, env=ON)
    for kw in ("PatientName", "PatientID", "PatientBirthDate", "PatientSex", "AccessionNumber"):
        assert kw in out and not out[kw].value, kw  # Z: present, zero length
    for kw in (
        "OtherPatientIDs",
        "OtherPatientIDsSequence",
        "PatientAddress",
        "PatientTelephoneNumbers",
    ):
        assert kw not in out, kw
    for kw in (
        "InstitutionAddress",
        "PerformingPhysicianName",
        "StudyDescription",
        "SeriesDescription",
    ):
        assert kw not in out, kw
    assert not out.ReferringPhysicianName and not out.StudyDate and not out.StudyID
    assert out.InstitutionName == out.OperatorsName == "ANONYMIZED"
    assert out.DeviceSerialNumber == "ANONYMIZED"
    assert out.PatientIdentityRemoved == "YES"
    assert "Basic" in out.DeidentificationMethod
    assert out.DeidentificationMethodCodeSequence[0].CodeValue == "113100"
    assert out.SOPClassUID == CTImageStorage  # not identifying, kept
    assert src.PatientName == NAME  # input untouched, new dataset returned


def test_private_overlay_and_curve_groups_removed():
    out = deidentify(study(1)[0], SALT, strict=False, env=ON)
    assert not [e for e in out.iterall() if e.tag.is_private]
    assert not [e for e in out if e.tag.group & 0xFF00 in (0x5000, 0x6000)]


def test_uids_remapped_consistently_within_study():
    slices = study(3)
    outs = [deidentify(s, SALT, strict=False, env=ON) for s in slices]
    assert len({o.StudyInstanceUID for o in outs}) == 1
    assert len({o.SeriesInstanceUID for o in outs}) == 1
    assert outs[0].StudyInstanceUID != slices[0].StudyInstanceUID
    assert len({o.SOPInstanceUID for o in outs}) == 3
    assert outs[1].ReferencedImageSequence[0].ReferencedSOPInstanceUID == outs[0].SOPInstanceUID
    assert outs[1].ReferencedImageSequence[0].ReferencedSOPClassUID == CTImageStorage
    assert outs[0].file_meta.MediaStorageSOPInstanceUID == outs[0].SOPInstanceUID
    assert all(len(o.SOPInstanceUID) <= 64 for o in outs)


def test_different_salts_give_different_uids():
    s = study(1)[0]
    a = deidentify(s, b"salt-a", strict=False, env=ON)
    b = deidentify(s, b"salt-b", strict=False, env=ON)
    assert a.StudyInstanceUID != b.StudyInstanceUID


def test_empty_salt_refused():
    with pytest.raises(ValueError):
        deidentify(study(1)[0], b"", strict=False, env=ON)


def test_serialized_output_has_no_synthetic_identifiers():
    s = study(2)[1]
    raw = serialize(deidentify(s, SALT, strict=False, env=ON))
    for needle in (NAME, "Nguyen", BIRTH, "FAKE-001", s.StudyInstanceUID, s.SOPInstanceUID):
        assert needle.encode() not in raw, needle


@pytest.mark.parametrize("env", [{}, {"WORKER_CT_ENABLED": "false"}])
def test_ct_flag_off_refused(env):
    with pytest.raises(DeidRejected) as exc:
        deidentify(study(1)[0], SALT, strict=False, env=env)
    assert exc.value.reason is Reason.CT_DISABLED


def test_burned_in_yes_rejected_without_leaking_values():
    s = study(1)[0]
    s.BurnedInAnnotation = "YES"
    with pytest.raises(DeidRejected) as exc:
        deidentify(s, SALT, strict=False, env=ON)
    assert exc.value.reason is Reason.BURNED_IN_YES and exc.value.action == "reject"
    assert NAME not in str(exc.value)


def test_burned_in_missing_or_secondary_capture_needs_review():
    s = study(1)[0]
    del s.BurnedInAnnotation
    assert check_burned_in(s, strict=False) == ("review", Reason.BURNED_IN_UNKNOWN)
    s.BurnedInAnnotation = "NO"
    s.ImageType = ["DERIVED", "SECONDARY"]
    assert check_burned_in(s, strict=False) == ("review", Reason.SECONDARY_CAPTURE)


def test_ocr_not_checked_is_never_clean_in_strict_mode():
    s = study(1)[0]
    assert check_burned_in(s, StubOcr(), strict=True) == ("review", Reason.OCR_NOT_CHECKED)
    assert check_burned_in(s, StubOcr(), strict=False) == ("pass", None)
    with pytest.raises(DeidRejected) as exc:
        deidentify(s, SALT, env=ON)  # strict by default
    assert exc.value.reason is Reason.OCR_NOT_CHECKED


def test_ocr_text_found_rejected():
    class FoundText:
        def check(self, ds: Dataset) -> str:
            return "text_found"

    assert check_burned_in(study(1)[0], FoundText()) == ("reject", Reason.OCR_TEXT_FOUND)
