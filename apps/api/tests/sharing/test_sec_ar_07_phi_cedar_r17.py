"""SEC-AR-07 / BR-006: decision table for phi_access.cedar (policy only, no database).

Not yet called from a request path: RLS + ownership checks enforce BR-006 today.
"""

from pathlib import Path
from typing import Any
from uuid import uuid4

import cedarpy
import pytest
from medilens.modules.sharing.infra import cedar

POLICY = (Path(cedar.__file__).parents[1] / "policies" / "phi_access.cedar").read_text()
NOW = 1_800_000_000
OWNER, ADMIN, OTHER = str(uuid4()), str(uuid4()), str(uuid4())


def _user(uid: str, is_admin: bool) -> dict[str, Any]:
    return {"uid": {"type": "User", "id": uid}, "attrs": {"is_admin": is_admin}, "parents": []}


ENTITIES = [
    _user(OWNER, False),
    _user(ADMIN, True),
    _user(OTHER, False),
    {
        "uid": {"type": "PhiRecord", "id": "r1"},
        "attrs": {"owner": {"__entity": {"type": "User", "id": OWNER}}},
        "parents": [],
    },
]


def _decide(who: str, action: str, grant_until: int) -> bool:
    request = {
        "principal": f'User::"{who}"',
        "action": f'Action::"{action}"',
        "resource": 'PhiRecord::"r1"',
        "context": {"now": NOW, "break_glass_expires": grant_until},
    }
    return bool(cedarpy.is_authorized(request, POLICY, ENTITIES).allowed)


@pytest.mark.parametrize(
    ("who", "action", "grant_until", "allowed"),
    [
        (OWNER, "read", 0, True),
        (OWNER, "write", 0, True),
        (OTHER, "read", 0, False),
        (OTHER, "read", NOW + 3600, False),  # a grant context does not help a non-admin
        (ADMIN, "read", 0, False),  # Admin without break-glass: denied
        (ADMIN, "write", 0, False),
        (ADMIN, "read", NOW + 3600, True),  # live break-glass: read
        (ADMIN, "read", NOW, False),  # expiry instant is exclusive
        (ADMIN, "write", NOW + 3600, False),  # break-glass never writes
    ],
)
def test_decision_table(who: str, action: str, grant_until: int, allowed: bool) -> None:
    assert _decide(who, action, grant_until) is allowed
