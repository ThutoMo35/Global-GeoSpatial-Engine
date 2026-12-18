"""Pollution/public-health provider discovery and scenario analytics API."""
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from app.services.environmental_health import (
    provider_catalog, search_pollution, search_health_indicator, scenario_probability,
)

router = APIRouter(prefix="/environmental-health", tags=["environmental-health"])

class ScenarioRequest(BaseModel):
    low: float
    central: float
    high: float
    threshold: float
    samples: int = Field(default=10000, ge=100, le=100000)
    seed: int = 42

@router.get("/providers")
def providers():
    return provider_catalog()

@router.get("/pollution")
async def pollution(country: str | None = None,
                    parameter: str = Query(default="pm25"),
                    limit: int = Query(default=100, ge=1, le=1000)):
    try:
        return await search_pollution(country=country, parameter=parameter, limit=limit)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Pollution provider unavailable: {type(exc).__name__}") from exc

@router.get("/health-indicator")
async def health_indicator(indicator: str, country: str | None = None,
                           top: int = Query(default=100, ge=1, le=1000)):
    try:
        return await search_health_indicator(indicator=indicator, country=country, top=top)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"WHO GHO provider unavailable: {type(exc).__name__}") from exc

@router.post("/scenario/probability")
def probability(payload: ScenarioRequest):
    try:
        return scenario_probability(**payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
