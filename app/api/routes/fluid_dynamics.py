from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from app.services.fluid_dynamics import FORMULAE, dimensionless_groups, divergence_2d

router=APIRouter(prefix="/fluid-dynamics",tags=["fluid-dynamics"])

class DimensionlessRequest(BaseModel):
 density:float=Field(gt=0)
 velocity:float=Field(gt=0)
 length:float=Field(gt=0)
 dynamic_viscosity:float=Field(gt=0)
 gravity:float=Field(default=9.80665,gt=0)
 surface_tension:float|None=Field(default=None,gt=0)
 thermal_conductivity:float|None=Field(default=None,gt=0)
 specific_heat:float|None=Field(default=None,gt=0)

class DivergenceRequest(BaseModel):
 u_x:list[list[float]]
 u_y:list[list[float]]
 dx:float=Field(gt=0)
 dy:float=Field(gt=0)

@router.get("/formulae")
def formulae(): return FORMULAE

@router.post("/dimensionless")
def groups(payload:DimensionlessRequest):
 try: return dimensionless_groups(**payload.model_dump())
 except ValueError as exc: raise HTTPException(status_code=422,detail=str(exc)) from exc

@router.post("/continuity-check-2d")
def continuity(payload:DivergenceRequest):
 try: return divergence_2d(**payload.model_dump())
 except ValueError as exc: raise HTTPException(status_code=422,detail=str(exc)) from exc
