"""API for geomagnetic, environmental and biohazard intelligence."""
from __future__ import annotations
from typing import Any
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from app.services.data_workspace import ingest_records, list_records
from app.services.planetary_health_intelligence import (
    catalogue, fetch_noaa_kp, fetch_intermagnet_field, validate_observation, trend_analysis,
    combinatorial_signal_review, assess_relative_safety, guardrail_assessment,
)
router=APIRouter(prefix="/planetary-health",tags=["planetary-environmental-biohazard"])

class ObservationBatch(BaseModel):
    records:list[dict[str,Any]]=Field(min_length=1,max_length=10000)
    dataset:str=Field(default="planetary_health_observations",min_length=1,max_length=120)

class SafetyRequest(BaseModel):
    factors:dict[str,float]

class SignalReview(BaseModel):
    signals:list[dict[str,Any]]=Field(default_factory=list,max_length=10000)

class AlertReview(BaseModel):
    domain:str=Field(min_length=1,max_length=40)
    source_status:str=Field(default="unverified",max_length=40)
    independent_sources:int=Field(default=0,ge=0,le=100)
    laboratory_confirmed:bool=False
    competent_authority_reviewed:bool=False
    confidence:float=Field(default=0,ge=0,le=1)

@router.get("/catalogue")
def get_catalogue():
    return catalogue()

@router.get("/geomagnetic/noaa-kp")
def poll_geomagnetic_kp():
    try:
        result=fetch_noaa_kp()
        records=[]
        for item in result["observations"]:
            if not item["observed_at"]: continue
            records.append({"domain":"geomagnetic","source":"NOAA SWPC planetary K-index",
                "observed_at":item["observed_at"],"metric":"planetary_kp","value":item["kp"],
                "unit":"Kp","quality_status":"provider_observation","evidence_url":result["source_url"]})
        if records:
            result["ingestion"]=ingest_records("planetary_health_observations","NOAA SWPC",records)
        return result
    except Exception as exc:
        raise HTTPException(status_code=502,detail=f"NOAA geomagnetic retrieval failed: {type(exc).__name__}") from exc


class IntermagnetPoll(BaseModel):
    observatory:str=Field(min_length=3,max_length=3)
    start:str=Field(min_length=20,max_length=40)
    stop:str=Field(min_length=20,max_length=40)
    cadence:str=Field(default="PT1M")
    quality:str=Field(default="definitive")

@router.post("/geomagnetic/intermagnet")
def poll_intermagnet(payload:IntermagnetPoll):
    try:
        result=fetch_intermagnet_field(payload.observatory,payload.start,payload.stop,
                                       payload.cadence,payload.quality)
        result["ingestion"]=ingest_records("planetary_health_observations",
                                             "INTERMAGNET BGS HAPI",result["observations"])
        return result
    except ValueError as exc:
        raise HTTPException(status_code=422,detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502,detail=f"INTERMAGNET retrieval failed: {type(exc).__name__}") from exc

@router.post("/observations/ingest")
def ingest_observations(payload:ObservationBatch):
    try:
        records=[validate_observation(x) for x in payload.records]
        result=ingest_records(payload.dataset,"planetary_health_observation_import",records)
        return {**result,"validated":len(records),"provenance_preserved":True}
    except (ValueError,TypeError) as exc:
        raise HTTPException(status_code=422,detail=str(exc)) from exc

@router.get("/observations")
def get_observations(dataset:str="planetary_health_observations",limit:int=5000):
    if not 1<=limit<=10000: raise HTTPException(status_code=422,detail="limit must be 1..10000")
    rows=list_records(dataset,limit)
    return {"dataset":dataset,"count":len(rows),"observations":[r["record"] for r in rows]}

@router.post("/trends/analyse")
def analyse_trends(payload:ObservationBatch):
    try: return trend_analysis(payload.records)
    except (ValueError,TypeError) as exc: raise HTTPException(status_code=422,detail=str(exc)) from exc

@router.post("/signals/combinations")
def review_combinations(payload:SignalReview):
    return combinatorial_signal_review(payload.signals)

@router.post("/risk/relative-safety")
def relative_safety(payload:SafetyRequest):
    try: return assess_relative_safety(payload.factors)
    except ValueError as exc: raise HTTPException(status_code=422,detail=str(exc)) from exc

@router.post("/alerts/guardrail-review")
def review_alert(payload:AlertReview):
    try: return guardrail_assessment(payload.model_dump())
    except ValueError as exc: raise HTTPException(status_code=422,detail=str(exc)) from exc
