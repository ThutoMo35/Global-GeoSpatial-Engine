"""Bounded deterministic analytics endpoints."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Any
from app.services.analytics import profile_table

router=APIRouter(prefix="/analytics",tags=["analytics"])
class ProfileRequest(BaseModel):
    records:list[dict[str,Any]]=Field(min_length=1,max_length=10000)
@router.post("/profile")
def table_profile(payload:ProfileRequest):
    try: return profile_table(payload.records)
    except ValueError as exc: raise HTTPException(status_code=422,detail=str(exc)) from exc
