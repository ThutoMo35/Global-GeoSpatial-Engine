"""Hardware compatibility and adaptive deployment capability endpoints."""
from __future__ import annotations

import secrets
from typing import Annotated

from fastapi import APIRouter, Header, HTTPException

from app.core.config import settings
from app.services.hardware_compatibility import compatibility_manifest, hardware_profile

router = APIRouter(prefix="/system", tags=["hardware-compatibility"])


def _require_token(supplied: str | None) -> None:
    expected = settings.maintenance_token
    if not expected:
        raise HTTPException(status_code=503, detail="Hardware diagnostics are disabled; configure GGE_MAINTENANCE_TOKEN.")
    if not supplied or not secrets.compare_digest(supplied, expected):
        raise HTTPException(status_code=403, detail="A valid maintenance token is required.")


@router.get("/capabilities")
def capabilities():
    """Public, non-fingerprinting compatibility manifest."""
    return compatibility_manifest()


@router.get("/hardware")
def hardware(x_gge_maintenance_token: Annotated[str | None, Header()] = None):
    """Detailed server/container hardware profile; maintenance-token protected."""
    _require_token(x_gge_maintenance_token)
    return hardware_profile()
