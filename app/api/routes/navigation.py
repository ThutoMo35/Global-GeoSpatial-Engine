"""Navigation exchange API; no routing engine or device connection is invoked."""
import json
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, field_validator

from app.services.navigation_exchange import (
    NavigationExchangeError,
    export_navigation_document,
    import_navigation_document,
)
from app.services.navigation_exchange_core import MAX_DOCUMENT_BYTES

router = APIRouter(prefix="/navigation", tags=["navigation"])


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