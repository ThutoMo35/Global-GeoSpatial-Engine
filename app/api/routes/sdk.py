"""Read-only developer SDK endpoints; intended for trusted local/dev use."""
from fastapi import APIRouter
from app.services.dev_sdk import sdk_manifest, capacity_manifest

router = APIRouter(prefix="/sdk", tags=["developer-sdk"])


@router.get("/manifest")
def manifest():
    return sdk_manifest()


@router.get("/capacity")
def capacity():
    return capacity_manifest()
