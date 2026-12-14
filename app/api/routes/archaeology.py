"""Read-only archaeology discovery API."""
from fastapi import APIRouter, HTTPException, Query
from app.services.archaeology import ArchaeologyProviderError, provider_catalog, search_archaeology
router=APIRouter(prefix="/archaeology",tags=["archaeology"])
@router.get("/providers")
def providers():
    return provider_catalog()
@router.get("/search")
def search(provider:str=Query(default="open_context"),q:str=Query(min_length=1,max_length=300),limit:int=Query(default=10,ge=1,le=50),bbox:str|None=None,start_year:int|None=None,stop_year:int|None=None):
    try:
        return search_archaeology(provider,q,limit=limit,bbox=bbox,start_year=start_year,stop_year=stop_year)
    except ValueError as exc:
        raise HTTPException(status_code=422,detail=str(exc)) from exc
    except ArchaeologyProviderError as exc:
        raise HTTPException(status_code=503,detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502,detail="Archaeology provider request failed.") from exc
