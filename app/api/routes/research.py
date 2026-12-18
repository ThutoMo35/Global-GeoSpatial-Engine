"""Scientific algorithms and provider rights catalogue API."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from app.services.executable_science import list_algorithms, execute_algorithm
from app.services.data_providers import provider_catalogue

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
