from fastapi import APIRouter, HTTPException

from app.models.spatial import GeoJSONFeatureCollection
from app.services.spatial import SpatialValidationError, summarize_feature_collection

router = APIRouter(prefix="/spatial", tags=["spatial"])


@router.post("/summary")
def spatial_summary(payload: GeoJSONFeatureCollection):
    try:
        return summarize_feature_collection(payload)
    except SpatialValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
