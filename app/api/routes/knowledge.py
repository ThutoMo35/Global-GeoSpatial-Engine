"""Searchable geoscience and environmental science knowledge endpoints."""
from fastapi import APIRouter, HTTPException, Query
from app.services.scientific_knowledge import knowledge_catalogue, search_knowledge

router = APIRouter(prefix="/knowledge", tags=["scientific-knowledge"])


@router.get("/catalogue")
def catalogue(domain: str | None = None, kind: str | None = None):
    try:
        return knowledge_catalogue(domain=domain, kind=kind)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/search")
def search(q: str = Query(min_length=1, max_length=160),
           domain: str | None = None, kind: str | None = None,
           limit: int = Query(default=20, ge=1, le=100)):
    try:
        return search_knowledge(q, domain=domain, kind=kind, limit=limit)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
