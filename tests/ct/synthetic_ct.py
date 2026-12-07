"""Synthetic CT series builder (S21-T209). Everything is generated in code and obviously fake.

Identifiers: Nguyen Van Test, 19000101. No binary DICOM is committed; pixel data is a few bytes.
"""

import io
import zipfile
from collections.abc import Iterable

from pydicom.dataset import Dataset, FileMetaDataset
from pydicom.sequence import Sequence
from pydicom.uid import CTImageStorage, ExplicitVRLittleEndian, generate_uid

NAME, BIRTH, PID = "Nguyen Van Test", "19000101", "FAKE-001"
IDENTIFIERS = (NAME, BIRTH, PID, "FAKE-ACC", "FAKE-HOSPITAL", "FAKE-NESTED", "FAKE-PRIVATE")


def make_slice(
    study: str,
    series: str,
    z: float,
    instance: int,
    *,
    modality: str = "CT",
    burned_in: str | None = "NO",
    normal_z: int = 1,
) -> Dataset:
    ds = Dataset()
    ds.file_meta = FileMetaDataset()
    ds.file_meta.TransferSyntaxUID = ExplicitVRLittleEndian
    ds.file_meta.MediaStorageSOPClassUID = CTImageStorage
    sop = generate_uid()
    ds.file_meta.MediaStorageSOPInstanceUID = sop
    ds.SOPClassUID, ds.SOPInstanceUID = CTImageStorage, sop
    ds.StudyInstanceUID, ds.SeriesInstanceUID = study, series
    ds.Modality, ds.ImageType = modality, ["ORIGINAL", "PRIMARY", "AXIAL"]
    if burned_in is not None:
        ds.BurnedInAnnotation = burned_in
    ds.PatientName, ds.PatientID, ds.PatientBirthDate = NAME, PID, BIRTH
    ds.AccessionNumber, ds.InstitutionName = "FAKE-ACC", "FAKE-HOSPITAL"
    ds.StudyDate = ds.SeriesDate = BIRTH
    ds.InstanceNumber = instance
    ds.ImagePositionPatient = [0.0, 0.0, z]
    # column cosine sign flips the normal: -1 is a reversed stack (HZ-031 ordering tests)
    ds.ImageOrientationPatient = [1, 0, 0, 0, normal_z, 0]
    ds.Rows = ds.Columns = 2
    ds.PixelSpacing = [0.8, 0.8]
    ds.PixelData = b"\x00\x01\x02\x03"
    ds.BitsAllocated, ds.BitsStored, ds.HighBit = 16, 16, 15
    ds.SamplesPerPixel, ds.PhotometricInterpretation, ds.PixelRepresentation = 1, "MONOCHROME2", 0
    ds.private_block(0x0009, "FAKE VENDOR", create=True).add_new(0x01, "LO", "FAKE-PRIVATE")
    nested = Dataset()
    nested.PatientID = "FAKE-NESTED"
    ds.OtherPatientIDsSequence = Sequence([nested])
    return ds


def series(n: int = 4, **kw) -> list[Dataset]:
    study, ser = generate_uid(), generate_uid()
    return [make_slice(study, ser, float(i), i + 1, **kw) for i in range(n)]


def serialize(ds: Dataset) -> bytes:
    buf = io.BytesIO()
    ds.save_as(buf, enforce_file_format=True)
    return buf.getvalue()


def to_zip(slices: Iterable[Dataset]) -> io.BytesIO:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for i, ds in enumerate(slices):
            z.writestr(f"IM{i:04d}.dcm", serialize(ds))
    buf.seek(0)
    return buf


# --- edge-case series (each returns a list of slices) ---
def shuffled() -> list[Dataset]:
    s = series(6)
    return [s[i] for i in (3, 0, 5, 1, 4, 2)]


def reversed_normal() -> list[Dataset]:
    return series(4, normal_z=-1)[::-1]


def duplicate_slice() -> list[Dataset]:
    s = series(3)
    return [*s, s[1]]


def missing_slice() -> list[Dataset]:
    s = series(5)
    return [s[0], s[1], s[3], s[4]]


def mixed_series() -> list[Dataset]:
    return [*series(2), *series(2)]


def huge_count_header() -> Dataset:
    """Header claims a giant volume; pixel data stays 4 bytes (parser must not trust it)."""
    ds = series(1)[0]
    ds.NumberOfFrames = 2_000_000
    ds.Rows = ds.Columns = 65535
    return ds
