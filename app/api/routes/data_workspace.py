"""Real-time provider polling, manual batch intake and current/history comparisons."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Any
from app.services.data_workspace import ingest_records, compare_periods
from app.services.data_connectors import fetch_provider_data

router=APIRouter(prefix="/data-workspace",tags=["data-workspace"])
class Batch(BaseModel):
    dataset:str=Field(min_length=1,max_length=120)
    source:str=Field(min_length=1,max_length=500)
    records:list[dict[str,Any]]=Field(min_length=1,max_length=10000)
    observed_at:str|None=None
class Poll(BaseModel):
    dataset:str=Field(min_length=1,max_length=120)
    connector_id:str
    parameters:dict[str,Any]
    purpose:str="research_noncommercial"
class Compare(BaseModel):
    dataset:str
    current_start:str
    current_end:str
    historical_start:str
    historical_end:str
    limit:int=Field(default=10000,ge=1,le=10000)

@router.post("/ingest")
def ingest(payload:Batch):
    try:return ingest_records(payload.dataset,payload.source,payload.records,payload.observed_at)
    except (ValueError,TypeError) as exc:raise HTTPException(status_code=422,detail=str(exc)) from exc

@router.post("/poll")
def poll(payload:Poll):
    try:
        fetched=fetch_provider_data(payload.connector_id,payload.parameters,purpose=payload.purpose)
        stored=ingest_records(payload.dataset,fetched["provenance"]["provider_url"],[fetched["data"]],fetched["provenance"]["retrieved_at"])
        return {"provider":fetched["connector"],"provenance":fetched["provenance"],"ingestion":stored,
          "collection_mode":"on_demand_poll","notice":"Provider polling is live per request; continuous background schedules require an explicitly configured worker and provider-specific quota/rights review."}
    except PermissionError as exc:raise HTTPException(status_code=403,detail=str(exc)) from exc
    except ValueError as exc:raise HTTPException(status_code=422,detail=str(exc)) from exc
    except Exception as exc:raise HTTPException(status_code=502,detail=f"Provider collection failed: {type(exc).__name__}") from exc

@router.post("/compare")
def compare(payload:Compare):
    try:return compare_periods(payload.dataset,payload.current_start,payload.current_end,payload.historical_start,payload.historical_end,payload.limit)
    except ValueError as exc:raise HTTPException(status_code=422,detail=str(exc)) from exc
