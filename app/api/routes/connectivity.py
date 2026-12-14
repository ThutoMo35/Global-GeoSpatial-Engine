from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from app.services.connectivity import connector_catalogue, validate_connector_manifest

router=APIRouter(prefix="/connectivity",tags=["connectivity"])

class ConnectorManifest(BaseModel):
 id:str
 name:str
 protocol:str
 base_url:str
 capabilities:list[str]=Field(min_length=1,max_length=50)
 auth_ref:str
 licence:str

@router.get("/catalogue")
def catalogue(): return connector_catalogue()

@router.post("/validate")
def validate(payload:ConnectorManifest):
 try: return validate_connector_manifest(payload.model_dump())
 except ValueError as exc: raise HTTPException(status_code=422,detail=str(exc)) from exc
