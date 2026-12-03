"""Special anatomy on the profile (plan 27.4). Illustration input only (BR-042)."""

from enum import Enum
from typing import Any, Protocol
from uuid import UUID

from medilens.core.errors import NotFound


class OrganStatus(str, Enum):
    present = "present"
    resected = "resected"
    transplanted = "transplanted"
    absent_congenital = "absent_congenital"
    partial = "partial"


class DeviceKind(str, Enum):
    implant = "implant"
    stent = "stent"
    pacemaker = "pacemaker"
    icd = "icd"
    joint_replacement = "joint_replacement"
    dental_implant = "dental_implant"
    other = "other"


class VariantCode(str, Enum):
    situs_inversus = "situs_inversus"
    single_kidney = "single_kidney"
    horseshoe_kidney = "horseshoe_kidney"
    dextrocardia = "dextrocardia"
    other = "other"


class Source(str, Enum):
    record = "record"
    patient_reported = "patient_reported"


class ProfileNotFound(NotFound):
    """Also used for other users' profiles: existence is never leaked."""

    def __init__(self) -> None:
        super().__init__("Resource not found.")


Anatomy = dict[str, list[dict[str, Any]]]  # keys: organ_status, devices, variants


class PatientRepository(Protocol):
    def owned_profile(self, subject: str, profile_id: UUID) -> UUID | None:
        """The user id when `subject` owns the live profile, else None."""
        ...

    def get_anatomy(self, profile_id: UUID) -> Anatomy: ...

    def set_anatomy(self, profile_id: UUID, anatomy: Anatomy) -> None: ...

    def record_viewer_open(self, profile_id: UUID) -> None: ...

    def audit(self, actor_id: UUID, action: str, profile_id: UUID) -> None: ...
