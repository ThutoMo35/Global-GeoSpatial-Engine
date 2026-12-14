from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services.system_workflow import (
    advance_workflow, create_workflow, get_workflow, workflow_catalogue,
)

router = APIRouter(prefix="/workflow", tags=["system-workflow"])


class WorkflowCreate(BaseModel):
    project: str = Field(min_length=1, max_length=200)
    objective: str = Field(min_length=1, max_length=2000)
    mode: str = "linear"
    definition: dict[str, Any] | None = None


class WorkflowAdvance(BaseModel):
    evidence: list[str] = Field(min_length=1, max_length=50)
    approved: bool = False
    next_stage: str | None = None


@router.get("/catalogue")
def catalogue():
    return workflow_catalogue()


@router.post("/runs")
def start_run(payload: WorkflowCreate):
    try:
        return create_workflow(payload.project, payload.objective, mode=payload.mode,
                               definition=payload.definition)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/runs/{run_id}")
def read_run(run_id: str):
    try:
        return get_workflow(run_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/runs/{run_id}/advance")
def advance_run(run_id: str, payload: WorkflowAdvance):
    try:
        return advance_workflow(run_id, payload.evidence, payload.approved,
                                next_stage=payload.next_stage)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        code = 409 if "approval" in str(exc) or "active" in str(exc) else 422
        raise HTTPException(status_code=code, detail=str(exc)) from exc
