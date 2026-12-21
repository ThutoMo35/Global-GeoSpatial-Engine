from fastapi import APIRouter,HTTPException
from pydantic import BaseModel,Field
from typing import Any,Literal
from app.services.ecological_research import biodiversity_indices,ecological_process_catalogue,feasibility_assessment
from app.services.predator_prey import simulate_predator_prey

router=APIRouter(prefix="/ecology",tags=["ecological-research"])
class DiversityRequest(BaseModel):
 counts:list[float]=Field(min_length=1,max_length=10000)
class FeasibilityRequest(BaseModel):
 criteria:list[dict[str,Any]]=Field(min_length=1,max_length=30)
 context:dict[str,Any]=Field(default_factory=dict)
class PredatorPreyRequest(BaseModel):
 model:Literal["classical","logistic_holling_ii"]="classical"
 initial_prey:float=Field(ge=0,le=1e12)
 initial_predators:float=Field(ge=0,le=1e12)
 duration:float=Field(gt=0,le=100000)
 time_step:float=Field(gt=0,le=100000)
 prey_growth_rate:float=Field(gt=0,le=100)
 attack_rate:float=Field(gt=0,le=100)
 predator_mortality:float=Field(gt=0,le=100)
 conversion_efficiency:float=Field(gt=0,le=100)
 carrying_capacity:float|None=Field(default=None,gt=0,le=1e12)
 handling_time:float=Field(default=0,ge=0,le=100000)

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

@router.post("/predator-prey/simulate")
def predator_prey(payload:PredatorPreyRequest):
 try: return simulate_predator_prey(**payload.model_dump())
 except ValueError as exc: raise HTTPException(status_code=422,detail=str(exc)) from exc
