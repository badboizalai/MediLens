from uuid import UUID

from medilens.modules.patient.domain.models import Anatomy, PatientRepository, ProfileNotFound


class PatientService:
    """The caller commits the DB transaction."""

    def __init__(self, repo: PatientRepository) -> None:
        self._repo = repo

    def get_anatomy(self, subject: str, profile_id: UUID) -> Anatomy:
        if self._repo.owned_profile(subject, profile_id) is None:
            raise ProfileNotFound
        anatomy = self._repo.get_anatomy(profile_id)
        self._repo.record_viewer_open(profile_id)  # the viewer's read = viewer.opened
        return anatomy

    def set_anatomy(self, subject: str, profile_id: UUID, anatomy: Anatomy) -> Anatomy:
        user = self._repo.owned_profile(subject, profile_id)
        if user is None:
            raise ProfileNotFound
        self._repo.set_anatomy(profile_id, anatomy)
        self._repo.audit(user, "profile.anatomy.update", profile_id)  # ids only, never the content
        return anatomy
