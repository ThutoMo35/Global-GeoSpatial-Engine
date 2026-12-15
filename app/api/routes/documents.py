"""Quarantined UTF-8 text-document intake for the GGE MVP."""
import hashlib
import json
import os
import uuid
from pathlib import Path
from fastapi import APIRouter, File, HTTPException, UploadFile

router = APIRouter(prefix="/documents", tags=["documents"])
MAX_BYTES = 10 * 1024 * 1024
ALLOWED = {".txt", ".md", ".csv", ".json"}
QUARANTINE = Path(os.getenv("GGE_UPLOAD_DIR", "var/quarantine"))


@router.post("/upload")
async def upload_document(file: UploadFile = File(...)):
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in ALLOWED:
        raise HTTPException(status_code=415, detail="Unsupported document type.")
    payload = await file.read(MAX_BYTES + 1)
    if not payload: raise HTTPException(status_code=400, detail="Empty document.")
    if len(payload) > MAX_BYTES: raise HTTPException(status_code=413, detail="Document exceeds 10 MiB limit.")
    try: decoded = payload.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise HTTPException(status_code=415, detail="Only UTF-8 text documents are supported.") from exc
    if suffix == ".json":
        try: json.loads(decoded)
        except json.JSONDecodeError as exc: raise HTTPException(status_code=422, detail="Invalid JSON document.") from exc
    QUARANTINE.mkdir(parents=True, exist_ok=True)
    document_id = str(uuid.uuid4())
    destination = QUARANTINE / f"{document_id}{suffix}"
    with destination.open("xb") as handle: handle.write(payload)
    return {"document_id": document_id, "filename": Path(file.filename or "document").name[:180],
            "media_type": file.content_type, "bytes": len(payload),
            "sha256": hashlib.sha256(payload).hexdigest(), "status": "quarantined_text_only",
            "synthesis_available": True}


@router.get("/{document_id}/synthesis")
def synthesize_document(document_id: str):
    if not document_id or any(c not in "0123456789abcdef-" for c in document_id.lower()):
        raise HTTPException(status_code=400, detail="Invalid document identifier.")
    matches = [p for p in QUARANTINE.glob(f"{document_id}.*") if p.suffix.lower() in ALLOWED]
    if len(matches) != 1: raise HTTPException(status_code=404, detail="Document not found.")
    content = matches[0].read_text(encoding="utf-8")
    lines = [line.strip() for line in content.splitlines() if line.strip()]
    return {"document_id": document_id, "method": "extractive_preview",
            "character_count": len(content), "line_count": len(lines), "key_passages": lines[:12],
            "notice": "Extractive preview only; not verified professional advice."}
