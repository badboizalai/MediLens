from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from medilens.modules.clinical.api.router import get_session
from medilens.modules.clinical.application.fhir_export import FhirExportService
from medilens.modules.clinical.infra.fhir_export_repository import SqlFhirExportRepository
from medilens.shared.auth import Principal, get_current_user

FHIR_JSON = "application/fhir+json"

router = APIRouter(tags=["clinical"])


@router.get(
    "/profiles/{profile_id}/export/fhir",
    response_class=JSONResponse,
    responses={
        200: {
            "description": "FHIR R4 Bundle (type collection) of the profile's confirmed data",
            "content": {FHIR_JSON: {"schema": {"type": "object"}}},
        },
        400: {"description": "Validation failed"},
        401: {"description": "Unauthenticated"},
        404: {"description": "Not found"},
    },
)
def export_fhir(
    profile_id: UUID,
    user: Annotated[Principal, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_session)],
) -> JSONResponse:
    """Owner only, audited. A structural R4 subset; not checked with the HL7 validator."""
    bundle = FhirExportService(SqlFhirExportRepository(session)).export(user.sub, profile_id)
    session.commit()  # the audit event
    return JSONResponse(bundle, media_type=FHIR_JSON)
