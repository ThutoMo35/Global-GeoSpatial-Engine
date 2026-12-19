"""Research file intake with provenance, hash and quarantine storage.

This endpoint stores original bytes only. It does not execute uploaded code,
extract archives, parse scientific formats or promote uploads to trusted data.
"""
from __future__ import annotations
import hashlib,json,os,uuid
from datetime import datetime,timezone
from pathlib import Path
from fastapi import APIRouter,File,Form,HTTPException,UploadFile

router=APIRouter(prefix="/research",tags=["research-uploads"])
MAX_BYTES=100*1024*1024
ALLOWED={".pdf",".txt",".md",".csv",".tsv",".json",".geojson",".xml",".zip",
         ".tif",".tiff",".nc",".netcdf",".h5",".hdf5",".grib",".grb",
         ".shp",".shx",".dbf",".prj",".gpkg",".kml",".kmz",".parquet",
         ".xlsx",".xls",".docx",".pptx",".ppt",".odt",".ods",".odp",".rtf",".html",".htm",
         ".png",".jpg",".jpeg",".webp",".avif",".bib",".ris"}
ROOT=Path(os.getenv("GGE_RESEARCH_UPLOAD_DIR","var/research/quarantine"))

@router.post("/uploads")
async def upload_research_file(
    file:UploadFile=File(...),
    title:str=Form(default=""),
    authors:str=Form(default=""),
    source:str=Form(default=""),
    doi:str=Form(default=""),
    licence:str=Form(default="unknown"),
    collected_at:str=Form(default=""),
    crs:str=Form(default=""),
    keywords:str=Form(default=""),
    notes:str=Form(default=""),
):
    original=Path(file.filename or "research-file").name
    suffix=Path(original).suffix.lower()
    if suffix not in ALLOWED:
        raise HTTPException(status_code=415,detail="Unsupported research file extension.")
    payload=await file.read(MAX_BYTES+1)
    if not payload:
        raise HTTPException(status_code=400,detail="Empty research file.")
    if len(payload)>MAX_BYTES:
        raise HTTPException(status_code=413,detail="Research upload exceeds 100 MiB.")
    # Reject obvious executable payloads; this is not a malware scanner.
    if suffix in {".sh",".exe",".dll",".py",".js",".bat",".ps1"}:
        raise HTTPException(status_code=415,detail="Executable uploads are not accepted.")
    record={
      "upload_id":str(uuid.uuid4()),"original_filename":original[:240],
      "title":title[:500],"authors":authors[:1000],"source":source[:1000],
      "doi":doi[:300],"licence":licence[:300],"collected_at":collected_at[:100],
      "crs":crs[:200],"keywords":keywords[:2000],"notes":notes[:4000],
      "media_type":file.content_type,"extension":suffix,"bytes":len(payload),
      "sha256":hashlib.sha256(payload).hexdigest(),
      "received_at":datetime.now(timezone.utc).isoformat(),
      "storage_status":"quarantined_original","content_processing":"not_run",
      "rights_status":"user_declared_unverified",
    }
    ROOT.mkdir(parents=True,exist_ok=True)
    destination=ROOT/f"{record['upload_id']}{suffix}"
    with destination.open("xb") as handle:
        handle.write(payload)
    manifest=ROOT/f"{record['upload_id']}.metadata.json"
    with manifest.open("x",encoding="utf-8") as handle:
        json.dump(record,handle,ensure_ascii=False,indent=2)
    return record | {"notice":"Original file and metadata are quarantined. Licence declaration is user-supplied and unverified. No parsing, OCR, archive extraction, code execution, scientific validation or trusted promotion occurs."}

@router.get("/uploads/{upload_id}")
def research_upload_metadata(upload_id:str):
    if not upload_id or any(ch not in "0123456789abcdef-" for ch in upload_id.lower()):
        raise HTTPException(status_code=400,detail="Invalid upload identifier.")
    path=ROOT/f"{upload_id}.metadata.json"
    if not path.is_file():
        raise HTTPException(status_code=404,detail="Research upload not found.")
    return json.loads(path.read_text(encoding="utf-8"))
