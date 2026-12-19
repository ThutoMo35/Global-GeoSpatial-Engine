"""Scientific algorithms and provider rights catalogue API."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from app.services.executable_science import list_algorithms, execute_algorithm
from app.services.data_providers import provider_catalogue
from app.services.research_intelligence import discover, scrutinise_research, critique_research, probe_research

router=APIRouter(prefix="/research",tags=["research-and-scientific-computing"])

class AlgorithmRun(BaseModel):
    algorithm_id: str = Field(min_length=1,max_length=100)
    parameters: dict

@router.get("/algorithms")
def algorithms(domain: str | None = None):
    return list_algorithms(domain)

@router.post("/algorithms/execute")
def execute(payload: AlgorithmRun):
    try:
        return execute_algorithm(payload.algorithm_id,payload.parameters)
    except ValueError as exc:
        raise HTTPException(status_code=422,detail=str(exc)) from exc

@router.get("/data-providers")
def providers(domain: str | None = None):
    try:
        return provider_catalogue(domain)
    except ValueError as exc:
        raise HTTPException(status_code=422,detail=str(exc)) from exc


class ResearchReview(BaseModel):
    item: dict

class DiscoveryRequest(BaseModel):
    query: str = Field(default="",max_length=300)
    domain: str | None = Field(default=None,max_length=40)
    source_type: str | None = Field(default=None,max_length=30)

@router.get("/discovery")
def research_discovery(query: str = "", domain: str | None = None, source_type: str | None = None):
    try:
        return discover(query,domain,source_type)
    except ValueError as exc:
        raise HTTPException(status_code=422,detail=str(exc)) from exc

@router.post("/scrutinise")
def scrutinise(payload: ResearchReview):
    try:
        return scrutinise_research(payload.item)
    except ValueError as exc:
        raise HTTPException(status_code=422,detail=str(exc)) from exc

@router.post("/critique")
def critique(payload: ResearchReview):
    try:
        return critique_research(payload.item)
    except ValueError as exc:
        raise HTTPException(status_code=422,detail=str(exc)) from exc


@router.post("/probe")
def probe(payload: ResearchReview):
    try:
        return probe_research(payload.item)
    except ValueError as exc:
        raise HTTPException(status_code=422,detail=str(exc)) from exc
