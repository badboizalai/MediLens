"""DICOM de-identification (PS3.15 Basic profile) on synthetic, obviously fake datasets."""

from io import BytesIO

import pytest
from medilens_worker.imaging.deid import (
    BASIC_PROFILE,
    SAFE_KEEP,
    DeidRejected,
    Reason,
    StubOcr,
    check_burned_in,
    deidentify,
    remap_uid,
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


# Rows of PS3.15 Table E.1-1 missed by round 1 (PR #266 review); must stay listed.
REVIEW_E11_ROWS = (
    "ConsultingPhysicianName",
    "PatientTelecomInformation",
    "PatientInstitutionResidence",
    "ClinicalTrialSponsorName",
    "ClinicalTrialSubjectID",
    "ScheduledProcedureStepDescription",
    "PatientBirthDateInAlternativeCalendar",
    "DateOfSecondaryCapture",
    "DateOfLastCalibration",
    "FrameAcquisitionDateTime",
    "StartAcquisitionDateTime",
    "RadiopharmaceuticalStartDateTime",
    "ScheduledProcedureStepStartDate",
    "DateTime",
    "SourceFrameOfReferenceUID",
    "StationAETitle",
    "AcquisitionProtocolName",
)
FAKE_ID, FAKE_AE = "ZZFAKEID99", "ZZFAKEAE"


def test_review_rows_of_table_e11_are_listed():
    assert [kw for kw in REVIEW_E11_ROWS if kw not in BASIC_PROFILE] == []


def attack_slice() -> tuple[Dataset, list[str]]:
    """Reviewer's attack dataset: identifiers spread over listed, unlisted, nested and meta tags."""
    ds = make_slice(generate_uid(), generate_uid(), generate_uid())
    ds.file_meta.SourceApplicationEntityTitle = FAKE_AE
    ds.PatientAge, ds.PatientWeight = "099Y", "70"
    ds.AcquisitionDateTime = BIRTH + "101010"
    ds.RequestAttributesSequence = Sequence([Dataset()])
    ds.RequestAttributesSequence[0].ScheduledProcedureStepDescription = NAME
    ds.ContentSequence = Sequence([Dataset()])
    ds.ContentSequence[0].TextValue = NAME
    ri = ds.ReferencedImageSequence[0]
    ri.PatientName = NAME
    ri.private_block(0x0011, "ZZVENDOR", create=True).add_new(0x01, "LO", NAME)
    src_for = generate_uid()
    for kw, value in {
        "ConsultingPhysicianName": NAME,
        "PatientTelecomInformation": NAME,
        "PatientBirthDateInAlternativeCalendar": BIRTH,
        "DateOfSecondaryCapture": BIRTH,
        "FrameAcquisitionDateTime": BIRTH + "101010",
        "DateOfLastCalibration": BIRTH,
        "ScheduledProcedureStepStartDate": BIRTH,
        "ScheduledProcedureStepDescription": NAME,
        "PerformedProcedureStepID": FAKE_ID,
        "StationAETitle": FAKE_AE,
        "ClinicalTrialSponsorName": NAME,
        "ClinicalTrialSubjectID": FAKE_ID,
        "PatientInstitutionResidence": NAME,
        "SourceFrameOfReferenceUID": src_for,
        "StartAcquisitionDateTime": BIRTH + "101010",
        "RadiopharmaceuticalStartDateTime": BIRTH + "101010",
        "AcquisitionProtocolName": NAME,
        "DateTime": BIRTH + "101010",
        "ProcedureStepLabel": NAME,
    }.items():
        setattr(ds, kw, value)
    uids = [
        ds.StudyInstanceUID,
        ds.SeriesInstanceUID,
        ds.SOPInstanceUID,
        ds.FrameOfReferenceUID,
        ri.ReferencedSOPInstanceUID,
        src_for,
    ]
    return ds, uids


def test_attack_dataset_leaks_nothing_when_serialized():
    src, uids = attack_slice()
    out = deidentify(src, SALT, strict=False, env=ON)
    raw = serialize(out)
    for needle in (NAME, "Nguyen", BIRTH, "FAKE-001", FAKE_ID, FAKE_AE, *uids):
        assert needle.encode() not in raw, needle
    assert "SourceApplicationEntityTitle" not in out.file_meta
    assert out.SourceFrameOfReferenceUID == remap_uid(uids[-1], SALT)


def test_fail_closed_removes_unlisted_pn_da_tm_and_free_text():
    ds = make_slice(generate_uid(), generate_uid())
    ds.EvaluatorName, ds.ScheduledStudyStartDate = NAME, BIRTH  # PN, DA
    ds.ScheduledStudyStartTime, ds.ProcedureStepLabel = "101010", NAME  # TM, LO
    ds.DecayCorrectionDateTime = BIRTH + "101010"  # DT
    ds.add_new(0x00400F10, "SH", NAME)  # public tag unknown to the dictionary
    out = deidentify(ds, SALT, strict=False, env=ON)
    for kw in (
        "EvaluatorName",
        "ScheduledStudyStartDate",
        "ScheduledStudyStartTime",
        "ProcedureStepLabel",
        "DecayCorrectionDateTime",
    ):
        assert kw not in BASIC_PROFILE and kw not in SAFE_KEEP, kw  # really unlisted
        assert kw not in out, kw
    assert 0x00400F10 not in out  # public tag unknown to the dictionary


def test_group_0010_keeps_only_zeroed_profile_attributes():
    ds = make_slice(generate_uid(), generate_uid())
    ds.PatientSpeciesDescription, ds.PatientAge, ds.PatientWeight = NAME, "099Y", "70"
    out = deidentify(ds, SALT, strict=False, env=ON)
    group10 = {e.keyword: e.value for e in out if e.tag.group == 0x0010}
    assert set(group10) == {"PatientName", "PatientID", "PatientBirthDate", "PatientSex"}
    assert not any(group10.values())


def test_unlisted_uids_remapped_but_class_and_dicom_uids_kept():
    ds = make_slice(generate_uid(), generate_uid(), generate_uid())
    src = generate_uid()
    ds.SOPInstanceUIDOfConcatenationSource = src  # UI, not in the table
    out = deidentify(ds, SALT, strict=False, env=ON)
    assert out.SOPInstanceUIDOfConcatenationSource == remap_uid(src, SALT)
    assert out.SOPClassUID == CTImageStorage
    assert out.ReferencedImageSequence[0].ReferencedSOPClassUID == CTImageStorage
    assert out.DeidentificationMethodCodeSequence[0].CodeValue == "113100"


def test_image_geometry_and_safe_attributes_kept():
    ds = make_slice(generate_uid(), generate_uid())
    ds.Rows = ds.Columns = 2
    ds.PixelSpacing, ds.SliceThickness = [0.5, 0.5], "1.0"
    ds.ImagePositionPatient, ds.ImageOrientationPatient = [0, 0, 0], [1, 0, 0, 0, 1, 0]
    ds.BitsAllocated, ds.BitsStored, ds.HighBit, ds.PixelRepresentation = 16, 12, 11, 0
    ds.PhotometricInterpretation, ds.SamplesPerPixel = "MONOCHROME2", 1
    ds.RescaleSlope, ds.RescaleIntercept, ds.RescaleType = "1", "-1024", "HU"
    ds.WindowCenter, ds.WindowWidth, ds.KVP, ds.BodyPartExamined = "40", "400", "120", "CHEST"
    ds.Manufacturer, ds.ConvolutionKernel = "SyntheticVendor", "B30f"
    ds.PixelData = b"\0" * 8
    out = deidentify(ds, SALT, strict=False, env=ON)
    for kw in (
        "Modality",
        "ImageType",
        "Rows",
        "PixelSpacing",
        "SliceThickness",
        "ImagePositionPatient",
        "ImageOrientationPatient",
        "BitsStored",
        "PhotometricInterpretation",
        "RescaleIntercept",
        "RescaleType",
        "WindowCenter",
        "KVP",
        "BodyPartExamined",
        "Manufacturer",
        "ConvolutionKernel",
        "PixelData",
    ):
        assert out[kw].value == ds[kw].value, kw


def test_media_storage_uid_remapped_without_sop_instance_uid():
    ds = make_slice(generate_uid(), generate_uid())
    original = ds.file_meta.MediaStorageSOPInstanceUID
    del ds.SOPInstanceUID
    out = deidentify(ds, SALT, strict=False, env=ON)
    assert out.file_meta.MediaStorageSOPInstanceUID == remap_uid(original, SALT)


def test_unknown_even_group_binary_tag_removed():
    ds = make_slice(generate_uid(), generate_uid())
    ds.add_new(0x00400F12, "OB", NAME.encode())  # public, no keyword, binary VR
    ds.add_new(0x00400F14, "US", 7)  # public, no keyword, numeric VR
    out = deidentify(ds, SALT, strict=False, env=ON)
    assert 0x00400F12 not in out and 0x00400F14 not in out
    assert NAME.encode() not in serialize(out)


def test_encrypted_mac_and_attribute_history_sequences_removed():
    ds = make_slice(generate_uid(), generate_uid())
    kws = (
        "EncryptedAttributesSequence",
        "MACParametersSequence",
        "OriginalAttributesSequence",
        "ModifiedAttributesSequence",
    )
    for kw in kws:
        assert BASIC_PROFILE[kw] == "X", kw
        setattr(ds, kw, Sequence([Dataset()]))
    ds.OriginalAttributesSequence[0].ModifyingSystem = NAME
    out = deidentify(ds, SALT, strict=False, env=ON)
    for kw in kws:
        assert kw not in out, kw
