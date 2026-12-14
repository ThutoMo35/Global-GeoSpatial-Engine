"""Read-only developer SDK endpoints; intended for trusted local/dev use."""
from fastapi import APIRouter
from app.services.dev_sdk import sdk_manifest, capacity_manifest\nfrom app.services.java_runtime import java_runtime_status

router = APIRouter(prefix="/sdk", tags=["developer-sdk"])


@router.get("/manifest")
def manifest():
    return sdk_manifest()


@router.get("/java")\ndef java_status():\n    return java_runtime_status()\n\n\n@router.get("/capacity")
def capacity():
    return capacity_manifest()
