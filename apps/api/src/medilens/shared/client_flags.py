"""GET /v1/flags: the client-safe feature flags, an explicit allowlist (never the AppConfig document)."""

from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from medilens.core.flags import flag_enabled
from medilens.shared.auth import Principal, get_current_user

router = APIRouter(tags=["flags"])


class ClientFlags(BaseModel):
    ct_viewer: bool


@router.get("/flags", responses={401: {"description": "Unauthenticated"}})
def get_flags(_: Annotated[Principal, Depends(get_current_user)]) -> ClientFlags:
    # Explicit allowlist: add a flag here only if the browser may know it.
    return ClientFlags(ct_viewer=flag_enabled("ct_viewer_enabled"))
