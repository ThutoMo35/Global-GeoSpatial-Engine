"""Authenticated operational diagnostics and bounded maintenance endpoints."""
from __future__ import annotations

import secrets
from typing import Annotated

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel

from app.core.config import settings
from app.core.system_ops import cleanup_temporary_files, compact_runtime, system_diagnostics

router = APIRouter(prefix="/system", tags=["system-operations"])


class CleanupRequest(BaseModel):
    dry_run: bool = True


def _require_maintenance_token(supplied: str | None) -> None:
    expected = settings.maintenance_token
    if not expected:
        raise HTTPException(status_code=503, detail="System maintenance is disabled; configure GGE_MAINTENANCE_TOKEN.")
    if not supplied or not secrets.compare_digest(supplied, expected):
        raise HTTPException(status_code=403, detail="A valid maintenance token is required.")


@router.get("/diagnostics")
def diagnostics(x_gge_maintenance_token: Annotated[str | None, Header()] = None):
    _require_maintenance_token(x_gge_maintenance_token)
    return system_diagnostics()


@router.post("/maintenance/compact")
def compact(x_gge_maintenance_token: Annotated[str | None, Header()] = None):
    _require_maintenance_token(x_gge_maintenance_token)
    return compact_runtime()


@router.post("/maintenance/cleanup")
def cleanup(
    request: CleanupRequest,
    x_gge_maintenance_token: str | None = Header(default=None),
):
    _require_maintenance_token(x_gge_maintenance_token)
    return cleanup_temporary_files(dry_run=request.dry_run)
