from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from app.services.geoscience import FORMULAE, HYPOTHESES, darcy_flow, water_balance, tectonic_velocity_from_euler_pole

router=APIRouter(prefix="/geoscience",tags=["geoscience"])

class DarcyRequest(BaseModel):
 hydraulic_conductivity:float=Field(gt=0)
 area:float=Field(gt=0)
 head_drop:float=Field(gt=0)
 flow_length:float=Field(gt=0)
 effective_porosity:float|None=Field(default=None,gt=0,le=1)
 aquifer_thickness:float|None=Field(default=None,gt=0)

class WaterBalanceRequest(BaseModel):
 precipitation_m3:float=Field(ge=0)
 evapotranspiration_m3:float=Field(ge=0)
 runoff_out_m3:float=Field(ge=0)
 groundwater_out_m3:float=Field(default=0,ge=0)
 groundwater_in_m3:float=Field(default=0,ge=0)
 abstraction_m3:float=Field(default=0,ge=0)

class EulerPoleRequest(BaseModel):
 latitude_deg:float
 longitude_deg:float
 pole_latitude_deg:float
 pole_longitude_deg:float
 angular_rate_deg_per_myr:float

@router.get("/formulae")
def formulae(): return FORMULAE

@router.get("/hypotheses")
def hypotheses(): return {"items":HYPOTHESES,"warning":"Hypotheses are testable proposals, not established findings."}

@router.post("/groundwater/darcy")
def groundwater_darcy(payload:DarcyRequest):
 try: return darcy_flow(**payload.model_dump())
 except ValueError as exc: raise HTTPException(status_code=422,detail=str(exc)) from exc

@router.post("/water-balance")
def basin_balance(payload:WaterBalanceRequest):
 try: return water_balance(**payload.model_dump())
 except ValueError as exc: raise HTTPException(status_code=422,detail=str(exc)) from exc

@router.post("/tectonics/euler-pole-speed")
def plate_speed(payload:EulerPoleRequest):
 try: return tectonic_velocity_from_euler_pole(**payload.model_dump())
 except ValueError as exc: raise HTTPException(status_code=422,detail=str(exc)) from exc
