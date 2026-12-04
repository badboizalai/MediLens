"""PostgreSQL reads for the FHIR export. Reuses the clinical adapter for user/RLS/observations."""

from uuid import UUID

from sqlalchemy import text

from medilens.modules.clinical.application.fhir_export import ExportCondition, ExportPatient
from medilens.modules.clinical.infra.sql_repository import SqlClinicalRepository


class SqlFhirExportRepository(SqlClinicalRepository):
    def patient(self, profile_id: UUID) -> ExportPatient:
        row = self._s.execute(
            text(
                "SELECT birth_year, sex_at_birth FROM identity.patient_profiles "
                "WHERE id = :p AND deleted_at IS NULL"
            ),
            {"p": profile_id},
        ).first()
        return ExportPatient(*row) if row else ExportPatient(None, None)

    def conditions(self, profile_id: UUID) -> list[ExportCondition]:
        rows = self._s.execute(
            text(
                "SELECT c.id, c.label, c.status, c.severity, c.stage, c.source, c.created_at, "
                "array_agg(bf.region_code ORDER BY bf.id) FILTER (WHERE bf.id IS NOT NULL), "
                "array_agg(bf.laterality ORDER BY bf.id) FILTER (WHERE bf.id IS NOT NULL) "
                "FROM clinical.conditions c LEFT JOIN clinical.body_findings bf "
                "ON bf.condition_id = c.id AND bf.deleted_at IS NULL "
                "WHERE c.profile_id = :p AND c.deleted_at IS NULL "
                "GROUP BY c.id ORDER BY c.id"
            ),
            {"p": profile_id},
        )
        return [
            ExportCondition(
                r[0],
                r[1],
                r[2],
                r[3],
                r[4],
                r[5],
                r[6],
                tuple(zip(r[7] or [], r[8] or [], strict=True)),
            )
            for r in rows
        ]

    def audit(self, actor_id: UUID, action: str, profile_id: UUID) -> None:
        self._s.execute(
            text(
                "INSERT INTO audit.audit_events (actor_id, action, resource_type, resource_id) "
                "VALUES (:a, :act, 'profile', :r)"
            ),
            {"a": actor_id, "act": action, "r": profile_id},
        )
