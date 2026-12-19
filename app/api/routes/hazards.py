"""Seismic data intake, catalogue analysis and hazard model registry APIs."""
from __future__ import annotations

from typing import Any
import json
import hashlib
from pathlib import Path
from datetime import datetime, timezone

from fastapi import APIRouter, File, HTTPException, UploadFile
from pydantic import BaseModel, Field

from app.services.data_workspace import ingest_records, list_records
from app.services.seismic_intelligence import (
    analyse_aftershock_decay,
    concept_catalogue,
    fetch_usgs_events,
    forecast_verification,
    seismic_analysis,
    validate_seismic_event_record,
)
from app.services.seismic_waveforms import analyse_waveform_bytes

router = APIRouter(prefix="/hazards", tags=["natural-hazards"])


class SeismicBatch(BaseModel):
    records: list[dict[str, Any]] = Field(min_length=1, max_length=10000)
    source: str = Field(default="user_supplied_seismic_catalogue", min_length=1, max_length=500)
    dataset: str = Field(default="seismic_events", min_length=1, max_length=120)


class USGSPoll(BaseModel):
    starttime: str = Field(min_length=10, max_length=40)
    endtime: str = Field(min_length=10, max_length=40)
    minmagnitude: float | None = Field(default=None, ge=-2, le=10)
    maxmagnitude: float | None = Field(default=None, ge=-2, le=10)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    maxradiuskm: float | None = Field(default=None, gt=0, le=20001.6)
    minlatitude: float | None = Field(default=None, ge=-90, le=90)
    maxlatitude: float | None = Field(default=None, ge=-90, le=90)
    minlongitude: float | None = Field(default=None, ge=-180, le=180)
    maxlongitude: float | None = Field(default=None, ge=-180, le=180)
    limit: int = Field(default=2000, ge=1, le=2000)
    dataset: str = Field(default="seismic_events", min_length=1, max_length=120)


class SeismicAnalysisRequest(BaseModel):
    dataset: str = Field(default="seismic_events", min_length=1, max_length=120)
    limit: int = Field(default=10000, ge=1, le=10000)
    completeness_magnitude: float = Field(default=2.5, ge=0, le=10)
    observation_years: float | None = Field(default=None, gt=0)


class ForecastVerificationRequest(BaseModel):
    probabilities: list[float] = Field(min_length=1, max_length=100000)
    observations: list[int] = Field(min_length=1, max_length=100000)
    decision_threshold: float = Field(default=0.5, gt=0, lt=1)


class AftershockRequest(BaseModel):
    dataset: str = Field(default="seismic_events", min_length=1, max_length=120)
    mainshock_time: str = Field(min_length=20, max_length=40)
    limit: int = Field(default=10000, ge=1, le=10000)


@router.get("/models")
def get_hazard_models():
    return concept_catalogue()


@router.get("/sources")
def get_hazard_sources():
    path = Path(__file__).resolve().parents[3] / "catalog" / "seismic_hazard_sources.json"
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=503, detail="Seismic source catalogue is unavailable or invalid.") from exc


@router.get("/seismic/concepts")
def get_seismic_concepts():
    return {"concepts": concept_catalogue()["seismic_theories_and_models"]}


@router.post("/seismic/ingest")
def ingest_seismic(payload: SeismicBatch):
    try:
        records = [validate_seismic_event_record(record) for record in payload.records]
        result = ingest_records(payload.dataset, payload.source, records)
        return {**result, "domain": "seismic", "analysis_ready": True}
    except (ValueError, TypeError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/seismic/poll/usgs")
def poll_usgs(payload: USGSPoll):
    try:
        query = payload.model_dump(exclude={"dataset"}, exclude_none=True)
        result = fetch_usgs_events(query)
        if payload.minmagnitude is not None:
            result["events"] = [e for e in result["events"] if e.get("magnitude") is not None and e["magnitude"] >= payload.minmagnitude]
        if payload.maxmagnitude is not None:
            result["events"] = [e for e in result["events"] if e.get("magnitude") is not None and e["magnitude"] <= payload.maxmagnitude]
        ingestion = ingest_records(payload.dataset, "USGS ComCat FDSN Event API", result["events"])
        return {
            "provider": result["provider"], "provider_url": result["provider_url"],
            "retrieved_at": result["retrieved_at"], "query": result["query"],
            "received_events": len(result["events"]), "ingestion": ingestion,
            "collection_mode": "on_demand_poll",
            "notice": "USGS catalogue updates are observational reports, not guaranteed instantaneous alerts. Continuous streaming requires a separately configured provider feed.",
        }
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"USGS collection failed: {type(exc).__name__}") from exc


@router.get("/seismic/events")
def get_seismic_events(dataset: str = "seismic_events", limit: int = 2000):
    try:
        rows = list_records(dataset, limit)
        return {"dataset": dataset, "count": len(rows), "events": [row["record"] for row in rows]}
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/seismic/analyse")
def analyse_seismic(payload: SeismicAnalysisRequest):
    try:
        rows = list_records(payload.dataset, payload.limit)
        events = [row["record"] for row in rows]
        return {
            "dataset": payload.dataset, "records_loaded": len(events),
            "analysis": seismic_analysis(events, payload.completeness_magnitude, payload.observation_years),
        }
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/seismic/aftershock-analysis")
def aftershock_analysis(payload: AftershockRequest):
    try:
        rows = list_records(payload.dataset, payload.limit)
        events = [row["record"] for row in rows]
        return analyse_aftershock_decay(events, payload.mainshock_time)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/seismic/waveforms/analyse")
async def analyse_seismic_waveform(file: UploadFile = File(...), dataset: str = "seismic_waveform_qc"):
    try:
        content = await file.read(50 * 1024 * 1024 + 1)
        result = analyse_waveform_bytes(content, file.filename or "waveform.mseed")
        digest = hashlib.sha256(content).hexdigest()
        result["content_sha256"] = digest
        result["ledger"] = ingest_records(
            dataset, "uploaded_waveform_qc",
            [{"id": digest, "observed_at": datetime.now(timezone.utc).isoformat(),
              "filename": result["filename"], "trace_count": result["trace_count"],
              "traces": result["traces"], "content_sha256": digest}],
        )
        return result
    except RuntimeError as exc:
        raise HTTPException(status_code=501, detail=str(exc)) from exc
    except (ValueError, TypeError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    finally:
        await file.close()


@router.post("/forecast/verify")
def verify_forecast(payload: ForecastVerificationRequest):
    try:
        return forecast_verification(
            payload.probabilities, payload.observations, payload.decision_threshold
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
