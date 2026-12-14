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
        "version": "0.6.6",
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
            "UN SDG indicator discovery and observation access",
            "environmental aspects and legal instrument research index",
            "meteorological forecasts and regional geological context",
            "hydrology provider access with geographic scope labels",
            "time-series anomaly, rolling mean and CUSUM pattern signals",
            "external-system connector contracts and protocol discovery",
            "Botswana-local CBNRM planning, governance and monitoring schema",
            "Navier-Stokes and fluid mechanics formula reference with dimensionless diagnostics",
            "plate tectonics, surface-water, groundwater and surface-subsurface exchange equation references",
            "testable research hypotheses with explicit falsification criteria",
            "gated re-engineering cycle blueprint",
            "scientific process catalogue with observation QA/QC and descriptive screening",
            "provenance-preserving quarantined observation batch ingestion",
            "passive local USB/serial device discovery and device safety policy",
            "append-only time-aware GeoJSON map layers with historical backfill and as-of snapshots",
            "ecological research catalogue and biodiversity indices",
            "evidence-qualified weighted research feasibility screening",
            "persistent end-to-end project workflow with evidence gates and human approval",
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
            "site-scale geological, groundwater and hydrological investigations",
            "full legal compliance engine and treaty-status verification",
            "seasonal decomposition, spatial autocorrelation and advanced pattern classifiers",
            "live third-party system connections pending endpoint credentials and integration tests",
            "automatic Bluetooth pairing and vendor-specific sensor drivers",
            "authenticated SensorThings/network gateway discovery and ingestion",
            "production ingestion warehouse, retention policies and trusted-data promotion workflow",
            "statutory CBNRM approval, rights and compliance determination",
            "validated general-purpose computational fluid dynamics solver",
            "full tectonic plate kinematic and geodynamic inversion engine",
            "calibrated surface-water and groundwater numerical models",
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
