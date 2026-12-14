"""REST endpoints for SDG, weather, geology, hydrology and pattern analysis."""
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from app.services.earth_intelligence import catalogue, sdg_goals, sdg_observations, weather, geology, usgs_water, detect_patterns, cluster_spatial_points

router=APIRouter(prefix="/earth-intelligence",tags=["earth-intelligence"])

class PatternRequest(BaseModel):
 values:list[float]=Field(min_length=8,max_length=100000)
 window:int=5
 z_threshold:float=2.5
 cusum_drift:float=0.5

@router.get("/catalogue")
def get_catalogue(): return catalogue()

@router.get("/sdg/goals")
async def goals():
 try: return await sdg_goals()
 except Exception as exc: raise HTTPException(status_code=502,detail=f"UN SDG API unavailable: {type(exc).__name__}") from exc

@router.get("/sdg/observations")
async def observations(indicator:str,area_code:int=72,start_year:int|None=None,end_year:int|None=None,page_size:int=100):
 try: return await sdg_observations(indicator,area_code,start_year,end_year,page_size)
 except ValueError as exc: raise HTTPException(status_code=422,detail=str(exc)) from exc
 except Exception as exc: raise HTTPException(status_code=502,detail=f"UN SDG API unavailable: {type(exc).__name__}") from exc

@router.get("/meteorology/forecast")
async def forecast(latitude:float,longitude:float,days:int=Query(default=7,ge=1,le=16)):
 try: return await weather(latitude,longitude,days)
 except ValueError as exc: raise HTTPException(status_code=422,detail=str(exc)) from exc
 except Exception as exc: raise HTTPException(status_code=502,detail=f"Weather provider unavailable: {type(exc).__name__}") from exc

@router.get("/geology/nearby")
async def geological_context(latitude:float,longitude:float):
 try: return await geology(latitude,longitude)
 except ValueError as exc: raise HTTPException(status_code=422,detail=str(exc)) from exc
 except Exception as exc: raise HTTPException(status_code=502,detail=f"Geology provider unavailable: {type(exc).__name__}") from exc

@router.get("/hydrology/usgs")
async def water_data(station_id:str,parameter_code:str|None=None):
 try: return await usgs_water(station_id,parameter_code)
 except ValueError as exc: raise HTTPException(status_code=422,detail=str(exc)) from exc
 except Exception as exc: raise HTTPException(status_code=502,detail=f"USGS water provider unavailable: {type(exc).__name__}") from exc

@router.post("/patterns/spatial-clusters")
def spatial_clusters(points:list[dict],epsilon_km:float=10.0,min_samples:int=3):
 try: return cluster_spatial_points(points,epsilon_km,min_samples)
 except ValueError as exc: raise HTTPException(status_code=422,detail=str(exc)) from exc

@router.post("/patterns/timeseries")
def patterns(payload:PatternRequest):
 try: return detect_patterns(payload.values,payload.window,payload.z_threshold,payload.cusum_drift)
 except ValueError as exc: raise HTTPException(status_code=422,detail=str(exc)) from exc
