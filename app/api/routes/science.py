from fastapi import APIRouter,HTTPException
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,uuid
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

@router.post("/observations/ingest")
def ingest(payload:ObservationBatch):
 try:
  screening=screen_observations(payload.records)
 except ValueError as exc:
  raise HTTPException(status_code=422,detail=str(exc)) from exc
 raw=json.dumps(payload.records,sort_keys=True,separators=(",",":"),allow_nan=False).encode("utf-8")
 digest=hashlib.sha256(raw).hexdigest()
 root=Path(os.getenv("GGE_INGEST_DIR","var/ingestion/quarantine"))
 root.mkdir(parents=True,exist_ok=True)
 batch_id=str(uuid.uuid4())
 destination=root/(batch_id+".json")
 with destination.open("xb") as handle: handle.write(raw)
 return {"batch_id":batch_id,"sha256":digest,"bytes":len(raw),
  "received_at":datetime.now(timezone.utc).isoformat(),"storage_status":"quarantined_original_batch",
  "screening":screening,"accepted_for_analysis":screening["accepted"],
  "quarantined_records":screening["quarantined"],
  "notice":"Original batch retained in quarantine. No device connection, calibration, unit conversion or automatic promotion to trusted datasets occurs."}
