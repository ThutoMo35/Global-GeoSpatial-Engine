from fastapi import APIRouter,HTTPException,Query
from pydantic import BaseModel,Field
from typing import Any
from app.services.temporal_layers import ingest_features,query_features

router=APIRouter(prefix="/maps",tags=["temporal-maps"])
class FeatureBatch(BaseModel):
 source:str=Field(min_length=1,max_length=300)
 features:list[dict[str,Any]]=Field(min_length=1,max_length=5000)

@router.post("/layers/{layer}/features")
def ingest(layer:str,payload:FeatureBatch):
 try: return ingest_features(layer,payload.features,payload.source)
 except ValueError as exc: raise HTTPException(status_code=422,detail=str(exc)) from exc

@router.get("/layers/{layer}/features")
def query(layer:str,start:str|None=None,end:str|None=None,at:str|None=None,
          limit:int=Query(default=5000,ge=1,le=10000)):
 try: return query_features(layer,start,end,at,limit)
 except ValueError as exc: raise HTTPException(status_code=422,detail=str(exc)) from exc
