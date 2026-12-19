"""Protected system blueprint, audit and controlled change management APIs."""
from typing import Annotated
from fastapi import APIRouter, Header, HTTPException, Query
from pydantic import BaseModel, Field
from app.core.config import settings
from app.services.system_governance import (system_blueprint,record_event,list_events,
 verify_audit_chain,create_change,list_changes,transition_change)

router=APIRouter(prefix="/governance",tags=["system-governance"])
def _auth(token):
    import secrets
    expected=settings.maintenance_token
    if not expected:raise HTTPException(503,"Governance writes and audit access are disabled; configure GGE_MAINTENANCE_TOKEN.")
    if not token or not secrets.compare_digest(token,expected):raise HTTPException(403,"Valid maintenance token required.")
class ChangeIn(BaseModel):
    title:str=Field(min_length=1,max_length=200)
    description:str=Field(min_length=1,max_length=5000)
    category:str
    risk:str
    requested_by:str=Field(min_length=1,max_length=120)
    rollback_plan:str=Field(min_length=1,max_length=3000)
    metadata:dict=Field(default_factory=dict)
class TransitionIn(BaseModel):
    status:str
    actor:str=Field(min_length=1,max_length=120)
    approved_by:str|None=None
class EventIn(BaseModel):
    actor:str=Field(min_length=1,max_length=120)
    event_type:str=Field(min_length=1,max_length=80)
    target:str=Field(min_length=1,max_length=300)
    details:dict=Field(default_factory=dict)

@router.get("/blueprint")
def blueprint():return system_blueprint(router_app)

@router.get("/changes")
def changes(limit:Annotated[int,Query(ge=1,le=500)]=100,status:str|None=None,
 x_gge_maintenance_token:Annotated[str|None,Header()]=None):
    _auth(x_gge_maintenance_token);return list_changes(limit,status)

@router.post("/changes")
def propose_change(payload:ChangeIn,x_gge_maintenance_token:Annotated[str|None,Header()]=None):
    _auth(x_gge_maintenance_token)
    try:return create_change(**payload.model_dump())
    except ValueError as exc:raise HTTPException(422,str(exc)) from exc

@router.post("/changes/{change_id}/transition")
def change_transition(change_id:str,payload:TransitionIn,x_gge_maintenance_token:Annotated[str|None,Header()]=None):
    _auth(x_gge_maintenance_token)
    try:
        result=transition_change(change_id,payload.status,payload.actor,payload.approved_by)
        if result is None:raise HTTPException(404,"Change record not found.")
        return result
    except ValueError as exc:raise HTTPException(409,str(exc)) from exc

@router.get("/audit")
def audit(limit:Annotated[int,Query(ge=1,le=500)]=100,event_type:str|None=None,
 x_gge_maintenance_token:Annotated[str|None,Header()]=None):
    _auth(x_gge_maintenance_token);return list_events(limit,event_type)

@router.get("/audit/verify")
def audit_verify(x_gge_maintenance_token:Annotated[str|None,Header()]=None):
    _auth(x_gge_maintenance_token);return verify_audit_chain()

@router.post("/audit/events")
def audit_event(payload:EventIn,x_gge_maintenance_token:Annotated[str|None,Header()]=None):
    _auth(x_gge_maintenance_token)
    return record_event(payload.actor,payload.event_type,payload.target,payload.details)

router_app=None
def bind_application(app):
    global router_app
    router_app=app
