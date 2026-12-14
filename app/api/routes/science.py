from fastapi import APIRouter,HTTPException
from pydantic import BaseModel,Field
from typing import Any
from app.services.science_processes import scientific_process_catalogue,screen_observations,descriptive_summary

router=APIRouter(prefix="/science",tags=["scientific-processes"])
class ObservationBatch(BaseModel):
 records:list[dict[str,Any]]=Field(min_length=1,max_length=10000)

@router.get("/processes")
def processes(): return scientific_process_catalogue()

@router.post("/observations/screen")
def screen(payload:ObservationBatch):
 try: return screen_observations(payload.records)
 except ValueError as exc: raise HTTPException(status_code=422,detail=str(exc)) from exc

@router.post("/observations/summary")
def summary(payload:ObservationBatch):
 try: return descriptive_summary(payload.records)
 except ValueError as exc: raise HTTPException(status_code=422,detail=str(exc)) from exc
