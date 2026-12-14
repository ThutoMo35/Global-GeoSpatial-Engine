from fastapi import APIRouter
from app.services.device_discovery import discover_local_devices,device_connection_policy

router=APIRouter(prefix="/devices",tags=["devices"])

@router.get("/discover")
def discover(): return discover_local_devices()

@router.get("/policy")
def policy(): return device_connection_policy()
