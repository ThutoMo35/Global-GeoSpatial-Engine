import json
from pathlib import Path

from fastapi import APIRouter, HTTPException

from app.core.config import settings

router = APIRouter(tags=["platform"])
PROFILE_DIR = Path(__file__).resolve().parents[3] / "country_profiles"


@router.get("/info")
def platform_info():
    return {
        "name": settings.service_name,
        "version": "0.5.0",
        "status": "foundation",
        "country_profile": settings.default_country,
        "language": settings.default_language,
        "implemented": [
            "GeoJSON FeatureCollection validation",
            "WGS84 coordinate bounds checks",
            "spatial summary and bounding box",
            "ellipsoidal area and distance helpers",
            "backend outlier and evidence-gap diagnostics",
            "Cronbach alpha helper",
            "fail-safe and AI ensemble interfaces",
            "quarantined text document intake",
            "developer SDK capability manifest",
            "evidence-linked claim abstention",
            "bounded permutations, combinations and factorial designs",
            "linear scenario extrapolation with range warnings",
            "optional stdio Model Context Protocol server",
            "read-only archaeological discovery API and MCP tools",
            "optional Java runtime detection",
            "deterministic tabular data profiling with robust outlier flags",
            "pollution and aggregate public-health provider adapters",
            "triangular Monte Carlo scenario exceedance probability analytics",
        ],
        "not_yet_implemented": [
            "production database and raster catalogue",
            "global authoritative data ingestion",
            "trained and independently evaluated AI models",
            "identity, MFA, RBAC and tenant isolation",
            "PDF/DOCX OCR, semantic synthesis and voice providers",
            "certified engineering or environmental workflows",
            "production-scale pollution ingestion and public-health data warehouse",
            "validated epidemiological exposure-response and disease-burden models",
        ],
    }


@router.get("/countries")
def countries():
    profiles = []
    for path in sorted(PROFILE_DIR.glob("*.json")):
        try:
            profiles.append(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, json.JSONDecodeError) as exc:
            raise HTTPException(status_code=500, detail=f"Invalid country profile: {path.name}") from exc
    return {"count": len(profiles), "profiles": profiles}
