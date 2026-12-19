from fastapi import APIRouter,HTTPException
from pydantic import BaseModel,Field
from typing import Any
from app.services.ecological_research import biodiversity_indices,ecological_process_catalogue,feasibility_assessment,ecological_theory_catalogue,apply_ecological_model

router=APIRouter(prefix="/ecology",tags=["ecological-research"])
class DiversityRequest(BaseModel):
 counts:list[float]=Field(min_length=1,max_length=10000)
class FeasibilityRequest(BaseModel):
 criteria:list[dict[str,Any]]=Field(min_length=1,max_length=30)
 context:dict[str,Any]=Field(default_factory=dict)

@router.get("/processes")
def processes(): return ecological_process_catalogue()

@router.post("/diversity")
def diversity(payload:DiversityRequest):
 try: return biodiversity_indices(payload.counts)
 except ValueError as exc: raise HTTPException(status_code=422,detail=str(exc)) from exc

@router.post("/feasibility")
def feasibility(payload:FeasibilityRequest):
 try: return feasibility_assessment(payload.criteria,payload.context)
 except ValueError as exc: raise HTTPException(status_code=422,detail=str(exc)) from exc


class EcologicalModelRequest(BaseModel):
 model_id:str=Field(min_length=1,max_length=80)
 values:dict[str,Any]

@router.get("/concepts")
def concepts():
 return ecological_theory_catalogue()

@router.post("/models/apply")
def apply_model(payload:EcologicalModelRequest):
 try: return apply_ecological_model(payload.model_id,payload.values)
 except ValueError as exc: raise HTTPException(status_code=422,detail=str(exc)) from exc
