from fastapi import APIRouter,HTTPException
from pydantic import BaseModel,Field
from typing import Any
from app.services.data_transform import transform_records

router=APIRouter(prefix="/data",tags=["data-manipulation"])
class TransformRequest(BaseModel):
 records:list[dict[str,Any]]=Field(min_length=1,max_length=10000)
 operations:list[dict[str,Any]]=Field(min_length=1,max_length=30)

@router.post("/transform")
def transform(payload:TransformRequest):
 try: return transform_records(payload.records,payload.operations)
 except ValueError as exc: raise HTTPException(status_code=422,detail=str(exc)) from exc
