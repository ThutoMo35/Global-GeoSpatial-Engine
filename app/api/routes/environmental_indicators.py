from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Any
from app.services.environmental_indicators import catalogue, calculate

router=APIRouter(prefix="/environmental-indicators",tags=["environmental-indicators"])

class IndicatorRequest(BaseModel):
    indicator_id: str = Field(min_length=1,max_length=80)
    values: dict[str,Any]

@router.get("/catalogue")
def get_catalogue():
    return catalogue()

@router.post("/calculate")
def calculate_indicator(payload: IndicatorRequest):
    try:
        return calculate(payload.indicator_id,payload.values)
    except ValueError as exc:
        raise HTTPException(status_code=422,detail=str(exc)) from exc
