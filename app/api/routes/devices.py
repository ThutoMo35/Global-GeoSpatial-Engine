"""Passive device inventory and vehicle compatibility assessment routes."""
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services.device_compatibility import evaluate_vehicle_compatibility
from app.services.device_discovery import (
    device_connection_policy,
    discover_local_devices,
)

router = APIRouter(prefix="/devices", tags=["devices"])


class VehicleCompatibilityRequest(BaseModel):
    make: str | None = Field(default=None, max_length=80)
    model: str | None = Field(default=None, max_length=100)
    model_year: int | None = Field(default=None, ge=1900, le=2100)
    region: str | None = Field(default=None, max_length=80)
    head_unit_manufacturer: str | None = Field(default=None, max_length=100)
    head_unit_model: str | None = Field(default=None, max_length=120)
    head_unit_part_number: str | None = Field(default=None, max_length=120)
    head_unit_os: str | None = Field(default=None, max_length=120)
    firmware: str | None = Field(default=None, max_length=120)
    android_auto_support: Literal["supported", "unsupported", "unknown"] = "unknown"
    android_automotive_os_support: Literal["supported", "unsupported", "unknown"] = "unknown"
    carplay_support: Literal["supported", "unsupported", "unknown"] = "unknown"
    usb_data_support: Literal["supported", "unsupported", "unknown"] = "unknown"
    external_gnss_support: Literal["supported", "unsupported", "unknown"] = "unknown"
    android_auto_connection: Literal[
        "wired", "wireless", "both", "unsupported", "unknown"
    ] = "unknown"
    carplay_connection: Literal[
        "wired", "wireless", "both", "unsupported", "unknown"
    ] = "unknown"
    evidence_refs: list[str] = Field(default_factory=list, max_length=10)


@router.get("/discover")
def discover():
    return discover_local_devices()


@router.get("/policy")
def policy():
    return device_connection_policy()


@router.post("/compatibility/evaluate")
def evaluate_compatibility(payload: VehicleCompatibilityRequest):
    """Evaluate a declared exact head-unit profile; performs no device connection."""
    try:
        return evaluate_vehicle_compatibility(payload.model_dump())
    except (TypeError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
