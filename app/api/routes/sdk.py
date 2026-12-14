"""Read-only developer SDK endpoints; intended for trusted local/dev use."""
from fastapi import APIRouter

from app.services.dev_sdk import sdk_manifest, capacity_manifest
from app.services.java_runtime import java_runtime_status

router = APIRouter(prefix="/sdk", tags=["developer-sdk"])


@router.get("/manifest")
def manifest():
    return sdk_manifest()


@router.get("/java")
def java_status():
    return java_runtime_status()


@router.get("/capacity")
def capacity():
    return capacity_manifest()
