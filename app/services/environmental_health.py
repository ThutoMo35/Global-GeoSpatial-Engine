"""Read-only pollution and public-health data adapters plus bounded scenario analytics."""
from __future__ import annotations

import os
import random
from datetime import datetime, timezone
from typing import Any

import httpx

OPENAQ_BASE = "https://api.openaq.org/v3"
WHO_GHO_BASE = "https://ghoapi.azureedge.net/api"
OPENAQ_PARAMETERS = {"pm25", "pm10", "no2", "so2", "o3", "co", "bc"}

PROVIDERS = [
    {"id": "openaq", "name": "OpenAQ API v3", "domain": "ambient_air_quality",
     "coverage": "Global, monitoring-network dependent", "access": "API key required",
     "status": "live_adapter", "url": "https://docs.openaq.org/",
     "variables": ["PM2.5", "PM10", "NO2", "SO2", "O3", "CO", "black carbon"],
     "caveat": "Coverage and validation vary by contributing provider; retain station metadata and licence."},
    {"id": "who_gho", "name": "WHO Global Health Observatory OData API", "domain": "public_health",
     "coverage": "Global, indicator and country dependent", "access": "Public read API",
     "status": "live_adapter", "url": "https://www.who.int/data/gho/info/gho-odata-api",
     "variables": ["health indicators", "mortality", "morbidity", "risk factors"],
     "caveat": "Aggregate indicator data; retain indicator definition, denominator, year and disaggregation."},
    {"id": "who_air_quality", "name": "WHO Ambient Air Quality Database V8", "domain": "ambient_air_quality",
     "coverage": "8,023 settlements in 127 WHO Member States/areas; 2010-2024",
     "access": "Download/database; not a real-time station API", "status": "catalogue_only",
     "url": "https://www.who.int/data/gho/data/themes/air-pollution/who-air-quality-database",
     "variables": ["annual mean PM2.5", "annual mean PM10", "annual mean NO2"],
     "caveat": "City/town annual means; not suitable for real-time exposure alerts or simplistic country rankings."},
]

def provider_catalog() -> dict:
    return {"providers": PROVIDERS, "count": len(PROVIDERS),
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "note": "Catalogue status distinguishes working read adapters from datasets requiring separate download/ingestion."}

def _normalise_openaq(row: dict[str, Any]) -> dict[str, Any]:
    coords = row.get("coordinates") or {}
    parameter = row.get("parameter") or {}
    period = row.get("period") or {}
    return {
        "source": "openaq", "source_id": row.get("id"),
        "location_id": row.get("locationId"), "location": row.get("location"),
        "country": row.get("country"), "city": row.get("locality"),
        "latitude": coords.get("latitude"), "longitude": coords.get("longitude"),
        "parameter": parameter.get("name"), "unit": row.get("unit"),
        "value": row.get("value"), "observed_at": (period.get("datetimeFrom") or {}).get("utc"),
        "provider": row.get("provider"), "raw": row,
    }

async def search_pollution(*, country: str | None = None, parameter: str = "pm25",
                           limit: int = 100, api_key: str | None = None) -> dict:
    """Find stations by pollutant, then fetch each station's latest sensor readings."""
    key = api_key or os.getenv("OPENAQ_API_KEY")
    if not key:
        raise ValueError("OpenAQ requires OPENAQ_API_KEY. Set it in the server environment; never send it in a URL.")
    parameter = parameter.lower()
    if parameter not in OPENAQ_PARAMETERS:
        raise ValueError(f"Unsupported parameter. Choose one of: {', '.join(sorted(OPENAQ_PARAMETERS))}.")
    if not 1 <= limit <= 100:
        raise ValueError("limit must be between 1 and 100.")
    if country and (len(country) != 2 or not country.isalpha()):
        raise ValueError("country must be a two-letter ISO country code.")
    headers = {"X-API-Key": key, "Accept": "application/json"}
    async with httpx.AsyncClient(timeout=20.0, headers=headers) as client:
        params_response = await client.get(f"{OPENAQ_BASE}/parameters", params={"limit": 100})
        params_response.raise_for_status()
        params_payload = params_response.json()
        match = next((p for p in params_payload.get("results", [])
                      if str(p.get("name", "")).lower() == parameter), None)
        if not match:
            return {"provider": "openaq", "count": 0, "datapoints": [],
                    "retrieved_at": datetime.now(timezone.utc).isoformat(),
                    "note": f"No OpenAQ parameter metadata found for {parameter}."}
        query: dict[str, Any] = {"parameters_id": match["id"], "limit": min(limit, 100)}
        if country:
            query["iso"] = country.upper()
        locations_response = await client.get(f"{OPENAQ_BASE}/locations", params=query)
        locations_response.raise_for_status()
        locations = locations_response.json().get("results", [])
        datapoints = []
        for location in locations[:limit]:
            location_id = location.get("id")
            if not location_id:
                continue
            latest_response = await client.get(
                f"{OPENAQ_BASE}/locations/{location_id}/latest",
                params={"limit": 100},
            )
            latest_response.raise_for_status()
            for reading in latest_response.json().get("results", []):
                sensor_id = reading.get("sensorsId")
                datapoints.append({
                    "source": "openaq", "source_id": sensor_id,
                    "location_id": location_id, "location": location.get("name"),
                    "country": (location.get("country") or {}).get("code"),
                    "latitude": (location.get("coordinates") or {}).get("latitude"),
                    "longitude": (location.get("coordinates") or {}).get("longitude"),
                    "parameter": parameter, "unit": match.get("units"),
                    "value": reading.get("value"),
                    "observed_at": (reading.get("datetime") or {}).get("utc"),
                    "sensor_id": sensor_id, "raw": reading,
                })
    return {"provider": "openaq", "count": len(datapoints), "datapoints": datapoints,
            "retrieved_at": datetime.now(timezone.utc).isoformat(),
            "provenance": {"endpoint": f"{OPENAQ_BASE}/locations and /locations/{{id}}/latest",
                           "query": {"country": country, "parameter": parameter, "limit": limit},
                           "licence": "Record/provider-specific; inspect source metadata before redistribution."}}

async def search_health_indicator(*, indicator: str, country: str | None = None,
                                  top: int = 100) -> dict:
    if not indicator or not indicator.replace("_", "").isalnum() or len(indicator) > 80:
        raise ValueError("indicator must be a WHO GHO indicator code.")
    if not 1 <= top <= 1000:
        raise ValueError("top must be between 1 and 1000.")
    params: dict[str, Any] = {"$top": top}
    if country:
        if len(country) != 3 or not country.isalpha():
            raise ValueError("country must be a three-letter ISO alpha-3 code.")
        params["$filter"] = f"SpatialDim eq '{country.upper()}'"
    async with httpx.AsyncClient(timeout=20.0, headers={"Accept": "application/json"}) as client:
        response = await client.get(f"{WHO_GHO_BASE}/{indicator}", params=params)
        response.raise_for_status()
        payload = response.json()
    rows = payload.get("value", [])
    return {"provider": "who_gho", "indicator": indicator, "count": len(rows),
            "datapoints": [{"source": "who_gho", "indicator_code": indicator,
                            "country_code": row.get("SpatialDim"), "country_name": row.get("SpatialDimDisplay"),
                            "year_start": row.get("TimeDimensionBegin"), "year_end": row.get("TimeDimensionEnd"),
                            "value": row.get("NumericValue"), "unit": row.get("Dim1"),
                            "sex": row.get("Dim2"), "age": row.get("Dim3"),
                            "raw": row} for row in rows],
            "retrieved_at": datetime.now(timezone.utc).isoformat(),
            "provenance": {"endpoint": f"{WHO_GHO_BASE}/{indicator}",
                           "query": {"country": country, "top": top},
                           "note": "Check indicator metadata for definition, unit, denominator and disaggregation."}}

def scenario_probability(*, low: float, central: float, high: float, threshold: float,
                         samples: int = 10000, seed: int = 42) -> dict:
    """Triangular Monte Carlo for exceedance probability; bounds are scenario assumptions."""
    values = (low, central, high, threshold)
    if any(not isinstance(v, (int, float)) for v in values):
        raise ValueError("Scenario inputs must be numeric.")
    if not low <= central <= high or low == high:
        raise ValueError("Require low <= central <= high and low < high.")
    if not 100 <= samples <= 100000:
        raise ValueError("samples must be between 100 and 100000.")
    rng = random.Random(seed)
    draws = [rng.triangular(low, high, central) for _ in range(samples)]
    exceed = sum(value > threshold for value in draws)
    ordered = sorted(draws)
    def q(p: float) -> float:
        return ordered[min(samples - 1, int((samples - 1) * p))]
    return {"algorithm": "triangular_monte_carlo_exceedance_v1",
            "scenario": {"best_case_assumption": low, "most_likely_assumption": central,
                         "worst_case_assumption": high, "threshold": threshold},
            "probability_exceed_threshold": exceed / samples,
            "probability_below_or_equal_threshold": 1 - exceed / samples,
            "simulated_samples": samples, "seed": seed,
            "distribution": {"p05": q(.05), "p50": q(.5), "p95": q(.95),
                             "mean": sum(draws) / samples},
            "interpretation": "Conditional on the supplied triangular distribution and bounds; not a forecast or measured probability.",
            "observations_modified": False}
