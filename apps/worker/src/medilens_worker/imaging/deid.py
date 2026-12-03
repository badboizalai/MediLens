"""DICOM de-identification: PS3.15 Annex E Basic Application Level Confidentiality Profile.

Fail closed: attributes the table does not list are removed (PN/DA/DT/TM/text VRs, group 0010)
or remapped (UI) unless allow-listed in SAFE_KEEP; tags without a dictionary keyword are removed.

Options NOT used: Retain Safe Private, Retain UIDs, Retain Longitudinal Dates, Clean Pixel Data.
Never log or put tag values into exceptions; only stable reason codes leave this module.
"""

from __future__ import annotations

import copy
import hashlib
import hmac
import os
from collections.abc import Mapping
from enum import Enum
from typing import Literal, Protocol

from pydicom.dataelem import DataElement
from pydicom.dataset import Dataset
from pydicom.multival import MultiValue
from pydicom.sequence import Sequence

# Source: DICOM PS3.15 2024b Annex E, Table E.1-1, "Basic Prof." column.
# Composite codes resolved to the most IOD-conformant single action: X/Z -> Z, X/D|Z/D|X/Z/D -> D.
# U* (sequences of references) is covered by recursing into every kept sequence.
BASIC_PROFILE: dict[str, str] = {
    "AccessionNumber": "Z",
    "AcquisitionComments": "X",
    "AcquisitionContextSequence": "X",
    "AcquisitionDate": "D",
    "AcquisitionDateTime": "D",
    "AcquisitionDeviceProcessingDescription": "D",
    "AcquisitionProtocolName": "X",
    "AcquisitionTime": "D",
    "ActualHumanPerformersSequence": "X",
    "AdditionalPatientHistory": "X",
    "AdmissionID": "X",
    "AdmittingDate": "X",
    "AdmittingDiagnosesCodeSequence": "X",
    "AdmittingDiagnosesDescription": "X",
    "AdmittingTime": "X",
    "AffectedSOPInstanceUID": "X",
    "Allergies": "X",
    "Arbitrary": "X",
    "AuthorObserverSequence": "X",
    "BranchOfService": "X",
    "CassetteID": "X",
    "ClinicalTrialProtocolID": "D",
    "ClinicalTrialProtocolName": "Z",
    "ClinicalTrialSiteID": "D",
    "ClinicalTrialSiteName": "Z",
    "ClinicalTrialSponsorName": "D",
    "ClinicalTrialSubjectID": "D",
    "ClinicalTrialSubjectReadingID": "D",
    "CommentsOnThePerformedProcedureStep": "X",
    "ConcatenationUID": "U",
    "ConfidentialityConstraintOnPatientDataDescription": "X",
    "ConsultingPhysicianIdentificationSequence": "X",
    "ConsultingPhysicianName": "X",
    "ContentCreatorIdentificationCodeSequence": "X",
    "ContentCreatorName": "Z",
    "ContentDate": "D",
    "ContentSequence": "X",
    "ContentTime": "D",
    "ContextGroupExtensionCreatorUID": "U",
    "ContrastBolusAgent": "D",
    "ContributionDescription": "X",
    "CountryOfResidence": "X",
    "CreatorVersionUID": "U",
    "CurrentPatientLocation": "X",
    "CurveDate": "X",
    "CurveTime": "X",
    "CustodialOrganizationSequence": "X",
    "DataSetTrailingPadding": "X",
    "Date": "X",
    "DateOfLastCalibration": "X",
    "DateOfSecondaryCapture": "X",
    "DateTime": "X",
    "DerivationDescription": "X",
    "DetectorID": "X",
    "DeviceSerialNumber": "D",
    "DeviceUID": "U",
    "DigitalSignaturesSequence": "X",
    "DigitalSignatureUID": "X",
    "DimensionOrganizationUID": "U",
    "DischargeDiagnosisDescription": "X",
    "DistributionAddress": "X",
    "DistributionName": "X",
    "EncryptedAttributesSequence": "X",
    "DoseReferenceUID": "U",
    "EndAcquisitionDateTime": "X",
    "EthnicGroup": "X",
    "ExpectedCompletionDateTime": "X",
    "FailedSOPInstanceUIDList": "Z",
    "FiducialUID": "U",
    "FillerOrderNumberImagingServiceRequest": "Z",
    "FrameAcquisitionDateTime": "X",
    "FrameComments": "X",
    "FrameOfReferenceUID": "U",
    "GantryID": "X",
    "GeneratorID": "X",
    "HumanPerformerName": "X",
    "HumanPerformerOrganization": "X",
    "IconImageSequence": "X",
    "IdentifyingComments": "X",
    "ImageComments": "X",
    "ImagePresentationComments": "X",
    "ImagingServiceRequestComments": "X",
    "Impressions": "X",
    "InstanceCoercionDateTime": "X",
    "InstanceCreationDate": "D",
    "InstanceCreationTime": "D",
    "InstanceCreatorUID": "U",
    "InstitutionAddress": "X",
    "InstitutionalDepartmentName": "X",
    "InstitutionCodeSequence": "Z",
    "InstitutionName": "D",
    "InsurancePlanIdentification": "X",
    "IntendedRecipientsOfResultsIdentificationSequence": "X",
    "InterpretationApproverSequence": "X",
    "InterpretationAuthor": "X",
    "InterpretationDiagnosisDescription": "X",
    "InterpretationIDIssuer": "X",
    "InterpretationRecorder": "X",
    "InterpretationText": "X",
    "InterpretationTranscriber": "X",
    "IrradiationEventUID": "U",
    "IssuerOfAccessionNumberSequence": "X",
    "IssuerOfAdmissionID": "X",
    "IssuerOfPatientID": "X",
    "IssuerOfServiceEpisodeID": "X",
    "LargePaletteColorLookupTableUID": "U",
    "LastMenstrualDate": "X",
    "MAC": "X",
    "MACParametersSequence": "X",
    "MedicalAlerts": "X",
    "MedicalRecordLocator": "X",
    "MilitaryRank": "X",
    "ModifiedAttributesSequence": "X",
    "ModifiedImageDescription": "X",
    "ModifyingDeviceID": "X",
    "NameOfPhysiciansReadingStudy": "X",
    "NamesOfIntendedRecipientsOfResults": "X",
    "ObservationUID": "U",
    "Occupation": "X",
    "OperatorIdentificationSequence": "X",
    "OperatorsName": "D",
    "OrderCallbackPhoneNumber": "X",
    "OrderEnteredBy": "X",
    "OrderEntererLocation": "X",
    "OriginalAttributesSequence": "X",
    "OtherPatientIDs": "X",
    "OtherPatientIDsSequence": "X",
    "OtherPatientNames": "X",
    "OverlayDate": "X",
    "OverlayTime": "X",
    "PaletteColorLookupTableUID": "U",
    "ParticipantSequence": "X",
    "PatientAddress": "X",
    "PatientAge": "X",
    "PatientAlternativeCalendar": "X",
    "PatientBirthDate": "Z",
    "PatientBirthDateInAlternativeCalendar": "X",
    "PatientBirthName": "X",
    "PatientBirthTime": "X",
    "PatientComments": "X",
    "PatientDeathDateInAlternativeCalendar": "X",
    "PatientID": "Z",
    "PatientInstitutionResidence": "X",
    "PatientInsurancePlanCodeSequence": "X",
    "PatientMotherBirthName": "X",
    "PatientName": "Z",
    "PatientPrimaryLanguageCodeSequence": "X",
    "PatientReligiousPreference": "X",
    "PatientSex": "Z",
    "PatientSexNeutered": "Z",
    "PatientSize": "X",
    "PatientState": "X",
    "PatientTelecomInformation": "X",
    "PatientTelephoneNumbers": "X",
    "PatientTransportArrangements": "X",
    "PatientWeight": "X",
    "PerformedLocation": "X",
    "PerformedProcedureStepDescription": "X",
    "PerformedProcedureStepEndDate": "X",
    "PerformedProcedureStepEndTime": "X",
    "PerformedProcedureStepID": "X",
    "PerformedProcedureStepStartDate": "X",
    "PerformedProcedureStepStartTime": "X",
    "PerformedStationAETitle": "X",
    "PerformedStationGeographicLocationCodeSequence": "X",
    "PerformedStationName": "X",
    "PerformedStationNameCodeSequence": "X",
    "PerformingPhysicianIdentificationSequence": "X",
    "PerformingPhysicianName": "X",
    "PersonAddress": "X",
    "PersonIdentificationCodeSequence": "D",
    "PersonName": "D",
    "PersonTelephoneNumbers": "X",
    "PhysicianApprovingInterpretation": "X",
    "PhysiciansOfRecord": "X",
    "PhysiciansOfRecordIdentificationSequence": "X",
    "PhysiciansReadingStudyIdentificationSequence": "X",
    "PlacerOrderNumberImagingServiceRequest": "Z",
    "PregnancyStatus": "X",
    "PreMedication": "X",
    "PresentationDisplayCollectionUID": "U",
    "ProtocolName": "D",
    "RadiopharmaceuticalStartDateTime": "X",
    "RadiopharmaceuticalStartTime": "X",
    "RadiopharmaceuticalStopDateTime": "X",
    "RadiopharmaceuticalStopTime": "X",
    "ReasonForStudy": "X",
    "ReasonForTheImagingServiceRequest": "X",
    "ReferencedDigitalSignatureSequence": "X",
    "ReferencedFrameOfReferenceUID": "U",
    "ReferencedPatientAliasSequence": "X",
    "ReferencedPatientSequence": "X",
    "ReferencedPerformedProcedureStepSequence": "X",
    "ReferencedSOPInstanceMACSequence": "X",
    "ReferencedSOPInstanceUID": "U",
    "ReferencedSOPInstanceUIDInFile": "U",
    "ReferringPhysicianAddress": "X",
    "ReferringPhysicianIdentificationSequence": "X",
    "ReferringPhysicianName": "Z",
    "ReferringPhysicianTelephoneNumbers": "X",
    "RegionOfResidence": "X",
    "RelatedFrameOfReferenceUID": "U",
    "RequestAttributesSequence": "X",
    "RequestedContrastAgent": "X",
    "RequestedProcedureComments": "X",
    "RequestedProcedureDescription": "Z",
    "RequestedProcedureID": "X",
    "RequestedProcedureLocation": "X",
    "RequestedSOPInstanceUID": "U",
    "RequestingPhysician": "X",
    "RequestingService": "X",
    "ResponsibleOrganization": "X",
    "ResponsiblePerson": "X",
    "ResultsComments": "X",
    "ResultsDistributionListSequence": "X",
    "ResultsIDIssuer": "X",
    "ReviewerName": "Z",
    "ScheduledHumanPerformersSequence": "X",
    "ScheduledPatientInstitutionResidence": "X",
    "ScheduledPerformingPhysicianIdentificationSequence": "X",
    "ScheduledPerformingPhysicianName": "X",
    "ScheduledProcedureStepDescription": "X",
    "ScheduledProcedureStepEndDate": "X",
    "ScheduledProcedureStepEndTime": "X",
    "ScheduledProcedureStepID": "X",
    "ScheduledProcedureStepLocation": "X",
    "ScheduledProcedureStepStartDate": "X",
    "ScheduledProcedureStepStartTime": "X",
    "ScheduledStationAETitle": "X",
    "ScheduledStationGeographicLocationCodeSequence": "X",
    "ScheduledStationName": "X",
    "ScheduledStationNameCodeSequence": "X",
    "SeriesDate": "D",
    "SeriesDescription": "X",
    "SeriesInstanceUID": "U",
    "SeriesTime": "D",
    "ServiceEpisodeDescription": "X",
    "ServiceEpisodeID": "X",
    "SOPInstanceUID": "U",
    "SourceFrameOfReferenceUID": "U",
    "SpecialNeeds": "X",
    "SpecimenUID": "U",
    "StartAcquisitionDateTime": "X",
    "StationAETitle": "X",
    "StationName": "D",
    "StorageMediaFileSetUID": "U",
    "StudyComments": "X",
    "StudyDate": "Z",
    "StudyDescription": "X",
    "StudyID": "Z",
    "StudyIDIssuer": "X",
    "StudyInstanceUID": "U",
    "StudyTime": "Z",
    "SynchronizationFrameOfReferenceUID": "U",
    "TargetUID": "U",
    "TemplateExtensionCreatorUID": "U",
    "TemplateExtensionOrganizationUID": "U",
    "TextComments": "X",
    "TextString": "X",
    "Time": "X",
    "TimeOfLastCalibration": "X",
    "TimeOfSecondaryCapture": "X",
    "TimezoneOffsetFromUTC": "X",
    "TopicAuthor": "X",
    "TopicKeywords": "X",
    "TopicSubject": "X",
    "TopicTitle": "X",
    "TransactionUID": "U",
    "UID": "U",
    "VerifyingObserverIdentificationCodeSequence": "Z",
    "VerifyingObserverName": "D",
    "VerifyingOrganization": "X",
    "VisitComments": "X",
}

# Fail closed for anything the table does not list: these VRs can carry names, dates or free text.
_IDENTIFYING_VRS = {"PN", "DA", "DT", "TM", "AE", "SH", "LO", "LT", "ST", "UT", "UC", "UR", "UN"}
# Unlisted attributes with an identifying VR that are kept because the viewer/pipeline needs them.
SAFE_KEEP = frozenset(
    {
        "CodeMeaning",
        "CodeValue",
        "CodingSchemeDesignator",
        "CodingSchemeVersion",
        "ConvolutionKernel",
        "FilterType",
        "Manufacturer",
        "ManufacturerModelName",
        "RescaleType",
        "SoftwareVersions",
        "SpecificCharacterSet",
        "WindowCenterWidthExplanation",
    }
)
_PROFILE_PATIENT_GROUP = 0x0010  # only its Z rows survive (zero length)
_DICOM_UID_ROOT = (
    "1.2.840.10008."  # SOP classes, transfer syntaxes, DICOM coding UIDs: not identifying
)
_META_DROP = (
    "SourceApplicationEntityTitle",
    "SendingApplicationEntityTitle",
    "ReceivingApplicationEntityTitle",
    "SourcePresentationAddress",
    "SendingPresentationAddress",
    "ReceivingPresentationAddress",
    "PrivateInformationCreatorUID",
    "PrivateInformation",
)

_DUMMY = {
    "DA": "20000101",
    "TM": "000000",
    "DT": "20000101000000",
    "AE": "ANON",
    "DS": "0",
    "IS": "0",
}
_SECONDARY_CAPTURE_PREFIX = "1.2.840.10008.5.1.4.1.1.7"


class Reason(str, Enum):
    """Stable reason codes (safe to log, persist and show)."""

    CT_DISABLED = "CT_DISABLED"
    BURNED_IN_YES = "BURNED_IN_YES"
    BURNED_IN_UNKNOWN = "BURNED_IN_UNKNOWN"
    SECONDARY_CAPTURE = "SECONDARY_CAPTURE"
    OCR_TEXT_FOUND = "OCR_TEXT_FOUND"
    OCR_NOT_CHECKED = "OCR_NOT_CHECKED"


Action = Literal["pass", "review", "reject"]
OcrResult = Literal["clean", "text_found", "not_checked"]


class DeidRejected(Exception):
    def __init__(self, action: Action, reason: Reason) -> None:
        super().__init__(f"{action}: {reason.value}")
        self.action, self.reason = action, reason


class BurnedInOcr(Protocol):
    def check(self, ds: Dataset) -> OcrResult: ...


class StubOcr:
    # shortcut: no pixel OCR yet, wire PaddleOCR/Textract on sampled slices before CT goes to users.
    def check(self, ds: Dataset) -> OcrResult:
        return "not_checked"


def check_burned_in(
    ds: Dataset, ocr: BurnedInOcr | None = None, *, strict: bool = True
) -> tuple[Action, Reason | None]:
    flag = str(ds.get("BurnedInAnnotation", "")).upper()
    if flag == "YES":
        return "reject", Reason.BURNED_IN_YES
    if flag != "NO":
        return "review", Reason.BURNED_IN_UNKNOWN
    if "SECONDARY" in ds.get("ImageType", []) or str(ds.get("SOPClassUID", "")).startswith(
        _SECONDARY_CAPTURE_PREFIX
    ):
        return "review", Reason.SECONDARY_CAPTURE
    result = (ocr or StubOcr()).check(ds)
    if result == "text_found":
        return "reject", Reason.OCR_TEXT_FOUND
    if result != "clean" and strict:
        return "review", Reason.OCR_NOT_CHECKED
    return "pass", None


def remap_uid(uid: str, salt: bytes) -> str:
    """Keyed, deterministic UID under the 2.25 (UUID-derived) root: same salt + uid -> same output."""
    digest = hmac.new(salt, uid.encode(), hashlib.sha256).digest()
    return f"2.25.{int.from_bytes(digest[:16], 'big')}"


def deidentify(
    ds: Dataset,
    salt: bytes,
    ocr: BurnedInOcr | None = None,
    *,
    strict: bool = True,
    env: Mapping[str, str] = os.environ,
) -> Dataset:
    """Return a de-identified copy of `ds`; raise DeidRejected (reason code only) if unsafe."""
    if env.get("WORKER_CT_ENABLED") != "true":
        raise DeidRejected("reject", Reason.CT_DISABLED)
    if not salt:
        raise ValueError("salt is required")
    action, reason = check_burned_in(ds, ocr, strict=strict)
    if reason is not None:
        raise DeidRejected(action, reason)

    out = copy.deepcopy(ds)
    _apply(out, salt)
    meta = getattr(out, "file_meta", None)
    if meta is not None:
        for kw in _META_DROP:
            meta.pop(kw, None)
        if "SOPInstanceUID" in out:
            meta.MediaStorageSOPInstanceUID = out.SOPInstanceUID
        elif meta.get("MediaStorageSOPInstanceUID"):
            meta.MediaStorageSOPInstanceUID = remap_uid(str(meta.MediaStorageSOPInstanceUID), salt)
    out.PatientIdentityRemoved = "YES"
    out.DeidentificationMethod = "PS3.15 Basic Application Level Confidentiality Profile"
    code = Dataset()
    code.CodeValue, code.CodingSchemeDesignator = "113100", "DCM"
    code.CodeMeaning = "Basic Application Confidentiality Profile"
    out.DeidentificationMethodCodeSequence = Sequence([code])
    return out


def _apply(ds: Dataset, salt: bytes) -> None:
    for elem in list(ds):
        if elem.tag.is_private or elem.tag.group & 0xFF00 in (0x5000, 0x6000):  # curves, overlays
            del ds[elem.tag]
            continue
        action = BASIC_PROFILE.get(elem.keyword) or _default_action(elem)
        if action == "X":
            del ds[elem.tag]
        elif action == "Z":
            elem.value = Sequence() if elem.VR == "SQ" else None
        elif action in ("D", "C"):  # shortcut: C uses the D dummy, no free-text cleaning heuristics
            elem.value = Sequence() if elem.VR == "SQ" else _DUMMY.get(elem.VR, "ANONYMIZED")
        elif action == "U" and elem.value:
            vals = elem.value if isinstance(elem.value, MultiValue) else [elem.value]
            new = [
                v if str(v).startswith(_DICOM_UID_ROOT) else remap_uid(str(v), salt) for v in vals
            ]
            elem.value = new if len(new) > 1 else new[0]
        elif elem.VR == "SQ":  # K: keep, but clean nested items (U* references etc.)
            for item in elem.value:
                _apply(item, salt)


def _default_action(elem: DataElement) -> str:
    """Fail closed for attributes Table E.1-1 does not list (incl. future editions)."""
    if elem.tag.group == _PROFILE_PATIENT_GROUP or not elem.keyword:  # unknown tags: any VR
        return "X"
    if elem.VR == "UI":
        return "U"
    if elem.VR in _IDENTIFYING_VRS and elem.keyword not in SAFE_KEEP:
        return "X"
    return "K"
