"""In-memory, obviously fake CT slices for tests. Never written to disk or committed."""

from __future__ import annotations

from pydicom.dataset import Dataset, FileMetaDataset
from pydicom.uid import ExplicitVRLittleEndian, generate_uid

CT_IMAGE_STORAGE = "1.2.840.10008.5.1.4.1.1.2"


def make_ct_slice(
    series_uid: str,
    index: int,
    *,
    z: float | None = None,
    pixel_spacing: tuple[float, float] = (0.8, 0.8),
    thickness: float = 2.0,
    orientation: tuple[float, ...] = (1, 0, 0, 0, 1, 0),
    modality: str = "CT",
    size: int = 4,
) -> Dataset:
    """One tiny slice; z (default index * thickness) is its offset along the slice normal."""
    z = index * thickness if z is None else z
    o = orientation
    normal = (  # row x col, so a flipped column direction reverses the normal
        o[1] * o[5] - o[2] * o[4],
        o[2] * o[3] - o[0] * o[5],
        o[0] * o[4] - o[1] * o[3],
    )
    ds = Dataset()
    ds.file_meta = FileMetaDataset()
    ds.file_meta.TransferSyntaxUID = ExplicitVRLittleEndian
    ds.file_meta.MediaStorageSOPClassUID = CT_IMAGE_STORAGE
    ds.SOPClassUID = CT_IMAGE_STORAGE
    ds.SOPInstanceUID = generate_uid()
    ds.file_meta.MediaStorageSOPInstanceUID = ds.SOPInstanceUID
    ds.PatientName = "Nguyen Van Test"
    ds.PatientBirthDate = "19000101"
    ds.Modality = modality
    ds.SeriesInstanceUID = series_uid
    ds.InstanceNumber = index + 1
    ds.ImagePositionPatient = [round(n * z, 6) for n in normal]
    ds.ImageOrientationPatient = list(o)
    ds.PixelSpacing = list(pixel_spacing)
    ds.SliceThickness = thickness
    ds.Rows = ds.Columns = size
    ds.SamplesPerPixel, ds.PhotometricInterpretation = 1, "MONOCHROME2"
    ds.BitsAllocated = ds.BitsStored = 16
    ds.HighBit, ds.PixelRepresentation = 15, 0
    ds.PixelData = bytes(size * size * 2)
    return ds


def make_ct_series(
    n: int = 5, *, reverse_normal: bool = False, series_uid: str | None = None, **kw
) -> list[Dataset]:
    uid = series_uid or generate_uid()
    orient = (1, 0, 0, 0, -1, 0) if reverse_normal else (1, 0, 0, 0, 1, 0)
    return [make_ct_slice(uid, i, orientation=orient, **kw) for i in range(n)]
