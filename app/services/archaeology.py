"""Read-only archaeological discovery adapters with explicit source provenance."""
from __future__ import annotations
import os
from typing import Any
import httpx

OPEN_CONTEXT_URL = "https://opencontext.org/query/.json"
EUROPEANA_URL = "https://api.europeana.eu/record/v2/search.json"
TIMEOUT = httpx.Timeout(15.0, connect=5.0)

class ArchaeologyProviderError(RuntimeError):
    pass

def provider_catalog() -> dict:
    return {"providers": [
        {"id":"open_context","status":"api_available","endpoint":OPEN_CONTEXT_URL,"auth":"none","format":"GeoJSON-LD/JSON-LD","coverage":"Global project-dependent","licence":"Record/project-specific; inspect item rights","docs":"https://opencontext.org/about/services"},
        {"id":"europeana","status":"api_available_key_required","endpoint":EUROPEANA_URL,"auth":"EUROPEANA_API_KEY via X-Api-Key header","format":"JSON","coverage":"European cultural heritage collections","licence":"Item-level rights; inspect before reuse","docs":"https://europeana.atlassian.net/wiki/spaces/EF/pages/2385739812/Search"},
        {"id":"ariadne","status":"catalogue_discovery_only","endpoint":"https://portal.ariadne-infrastructure.eu/","auth":"Portal access; machine API adapter not verified","format":"Catalogue records","coverage":"Multi-country archaeological research","licence":"Provider/dataset-specific","docs":"https://www.ariadne-research-infrastructure.eu/portal/"},
        {"id":"tdar","status":"catalogue_discovery_only","endpoint":"https://core.tdar.org/","auth":"Check resource access conditions","format":"Repository records","coverage":"International archaeological archive","licence":"Resource-specific","docs":"https://tdar-arch.atlassian.net/wiki/spaces/TDAR/overview"},
    ], "policy":"Discovery results are leads, not verified archaeological facts. Preserve item rights, provider, date, coordinates and uncertainty."}

def _open_context_search(query: str, limit: int, bbox: str | None, start_year: int | None, stop_year: int | None) -> dict:
    params: dict[str, Any] = {"q":query,"response":"geo-record,metadata","rows":limit}
    if bbox:
        coords=[float(v.strip()) for v in bbox.split(",")]
        if len(coords)!=4 or not (-180<=coords[0]<=180 and -90<=coords[1]<=90 and -180<=coords[2]<=180 and -90<=coords[3]<=90 and coords[0]<coords[2] and coords[1]<coords[3]):
            raise ValueError("bbox must be west,south,east,north in WGS84 decimal degrees.")
        params["bbox"]=bbox
    if start_year is not None: params["allevent-start"]=start_year
    if stop_year is not None: params["allevent-stop"]=stop_year
    response=httpx.get(OPEN_CONTEXT_URL,params=params,headers={"Accept":"application/geo+json, application/ld+json, application/json","User-Agent":"GGE-Archaeology-Client/0.1 (read-only research integration)"},timeout=TIMEOUT,follow_redirects=True)
    response.raise_for_status()
    return {"provider":"open_context","source_url":str(response.url),"retrieved_via":"Open Context Query API","result":response.json(),"rights_warning":"Check project/item-level rights before downloading or reusing media/data."}

def _europeana_search(query: str, limit: int) -> dict:
    key=os.getenv("EUROPEANA_API_KEY")
    if not key: raise ArchaeologyProviderError("EUROPEANA_API_KEY is not configured; Open Context search remains available.")
    response=httpx.get(EUROPEANA_URL,params={"query":query,"rows":limit,"profile":"standard"},headers={"X-Api-Key":key,"Accept":"application/json"},timeout=TIMEOUT,follow_redirects=True)
    response.raise_for_status()
    data=response.json()
    items=[{"id":i.get("id"),"title":i.get("title"),"type":i.get("type"),"provider":i.get("dataProvider"),"country":i.get("country"),"year":i.get("year"),"preview":i.get("edmPreview"),"rights":i.get("rights"),"record_url":i.get("guid")} for i in data.get("items",[])]
    return {"provider":"europeana","source_url":str(response.url).split("?")[0],"retrieved_via":"Europeana Search API","total_results":data.get("totalResults"),"items":items,"rights_warning":"Europeana rights are item-specific; verify each rights URI before reuse."}

def search_archaeology(provider: str, query: str, *, limit: int=10, bbox: str | None=None, start_year: int | None=None, stop_year: int | None=None) -> dict:
    query=query.strip()
    if not query or len(query)>300: raise ValueError("query must contain 1-300 characters.")
    if not 1<=limit<=50: raise ValueError("limit must be between 1 and 50.")
    if start_year is not None and stop_year is not None and start_year>stop_year: raise ValueError("start_year must not exceed stop_year.")
    if provider=="open_context": return _open_context_search(query,limit,bbox,start_year,stop_year)
    if provider=="europeana": return _europeana_search(query,limit)
    if provider in {"ariadne","tdar"}: raise ArchaeologyProviderError(f"{provider} is catalogued for discovery; a verified machine API adapter is not yet implemented.")
    raise ValueError("provider must be open_context, europeana, ariadne or tdar.")
