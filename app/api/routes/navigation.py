"""Navigation exchange API; no routing engine or device connection is invoked."""
import json
from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field, ValidationError, field_validator

from app.services.navigation_exchange import (
    NavigationExchangeError,
    export_navigation_document,
    import_navigation_document,
)
from app.services.navigation_exchange_core import MAX_DOCUMENT_BYTES
from app.services.offline_navigation import (
    OfflineManifestError,
    validate_offline_package_manifest,
)

router = APIRouter(prefix="/navigation", tags=["navigation"])
MAX_MANIFEST_BYTES = 512_000


class NavigationImportRequest(BaseModel):
    format: Literal["geojson", "gpx", "kml"]
    content: str = Field(min_length=1, max_length=2_000_000)


class NavigationExportRequest(BaseModel):
    format: Literal["geojson", "gpx", "kml"]
    feature_collection: dict

    @field_validator("feature_collection")
    @classmethod
    def enforce_exchange_size(cls, value: dict) -> dict:
        try:
            size = len(json.dumps(value, ensure_ascii=False, allow_nan=False).encode("utf-8"))
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError("feature_collection must contain finite JSON values") from exc
        if size > MAX_DOCUMENT_BYTES:
            raise ValueError("feature_collection exceeds the 2 MB exchange limit")
        return value


class OfflinePackageManifestRequest(BaseModel):
    manifest: dict

    @field_validator("manifest")
    @classmethod
    def enforce_manifest_size(cls, value: dict) -> dict:
        try:
            size = len(
                json.dumps(value, ensure_ascii=False, allow_nan=False).encode("utf-8")
            )
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError("manifest must contain finite JSON values") from exc
        if size > MAX_MANIFEST_BYTES:
            raise ValueError("manifest exceeds the 512 KB metadata limit")
        return value


@router.post("/exchange/import")
def import_exchange(payload: NavigationImportRequest):
    try:
        return import_navigation_document(payload.format, payload.content)
    except NavigationExchangeError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/exchange/export")
def export_exchange(payload: NavigationExportRequest):
    try:
        return export_navigation_document(payload.format, payload.feature_collection)
    except NavigationExchangeError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/offline/packages/validate")
async def validate_offline_package(request: Request):
    raw_body = bytearray()
    async for chunk in request.stream():
        if len(raw_body) + len(chunk) > MAX_MANIFEST_BYTES:
            raise HTTPException(status_code=413, detail="manifest exceeds the 512 KB metadata limit")
        raw_body.extend(chunk)
    try:
        payload = OfflinePackageManifestRequest.model_validate_json(bytes(raw_body))
    except ValidationError as exc:
        raise HTTPException(status_code=422, detail="Invalid offline package manifest request") from exc
    try:
        return validate_offline_package_manifest(payload.manifest)
    except OfflineManifestError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
