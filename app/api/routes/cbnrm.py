from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.services.cbnrm import cbnrm_catalogue, validate_cb_nrm_project

router=APIRouter(prefix="/cbnrm",tags=["Botswana CBNRM"])

class CBNRMProject(BaseModel):
 project_name:str
 community_id:str
 district:str
 resource_themes:list[str]
 management_plan_period:str
 consultation_evidence:list[str]

@router.get("/catalogue")
def catalogue(): return cbnrm_catalogue()

@router.post("/screen")
def screen(payload:CBNRMProject):
 try: return validate_cb_nrm_project(payload.model_dump())
 except ValueError as exc: raise HTTPException(status_code=422,detail=str(exc)) from exc
