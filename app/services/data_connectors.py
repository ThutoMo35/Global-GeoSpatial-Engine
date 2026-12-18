"""Allowlisted provider adapters with conservative rights preflight and provenance.

These adapters are implemented but have not been live-verified in GGE. A
caller-supplied licence string is evidence metadata only; it never authorizes
commercial use.
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import math

import httpx

MAX_RESPONSE_BYTES = 10 * 1024 * 1024
MAX_TIMEOUT_SECONDS = 60

CONNECTORS = {
    "open-meteo-forecast": {
        "domain": "atmosphere",
        "url": "https://api.open-meteo.com/v1/forecast",
        "licence": "CC-BY-4.0",
        "usage_policy": "free_api_noncommercial_only",
        "attribution": "Open-Meteo and underlying model providers; cite and disclose modifications",
        "fields": ["latitude", "longitude", "current", "hourly", "daily", "timezone"],
    },
    "open-meteo-marine": {
        "domain": "marine",
        "url": "https://marine-api.open-meteo.com/v1/marine",
        "licence": "CC-BY-4.0",
        "usage_policy": "free_api_noncommercial_only",
        "attribution": "Open-Meteo and underlying model providers; cite and disclose modifications",
        "fields": ["latitude", "longitude", "hourly", "daily", "timezone"],
    },
    "gbif-occurrences": {
        "domain": "land",
        "url": "https://api.gbif.org/v1/occurrence/search",
        "licence": "record_level",
        "usage_policy": "record_and_publisher_terms_required",
        "attribution": "Preserve every record licence, rights holder, publisher identifier and dataset DOI",
        "fields": [
            "scientificName", "country", "decimalLatitude", "decimalLongitude",
            "limit", "offset",
        ],
    },
    "nasa-cmr-search": {
        "domain": "land",
        "url": "https://cmr.earthdata.nasa.gov/search/granules.json",
        "licence": "collection_specific",
        "usage_policy": "collection_terms_required",
        "attribution": "Preserve collection DOI, provider and collection-specific citation",
        "fields": ["short_name", "bounding_box", "temporal", "page_size"],
    },
}


def connector_catalogue() -> dict:
    return {
        "connectors": [
            {
                "id": key,
                **value,
                "status": "implemented_not_live_verified",
            }
            for key, value in CONNECTORS.items()
        ],
        "notice": (
            "Adapters have not been live-verified by GGE. Catalogue policy metadata "
            "is not proof of endpoint availability, dataset coverage or licence permission."
        ),
    }


def _validate_parameters(connector_id: str, parameters: dict) -> None:
    spec = CONNECTORS[connector_id]
    if not isinstance(parameters, dict) or set(parameters) - set(spec["fields"]):
        raise ValueError("Unsupported connector parameters")
    for key, value in parameters.items():
        if isinstance(value, bool):
            raise ValueError(f"{key} must not be a boolean")
        if isinstance(value, (int, float)):
            if not math.isfinite(float(value)):
                raise ValueError(f"{key} must be finite")
        elif isinstance(value, str):
            if len(value) > 2048 or any(ord(ch) < 32 for ch in value):
                raise ValueError(f"{key} is too long or contains control characters")
        else:
            raise ValueError(f"{key} must be a scalar string or finite number")

    if connector_id.startswith("open-meteo"):
        for key, lower, upper in (
            ("latitude", -90, 90),
            ("longitude", -180, 180),
        ):
            value = parameters.get(key)
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(float(value))
                or not lower <= value <= upper
            ):
                raise ValueError(f"Valid {key} required")

    if connector_id == "gbif-occurrences":
        country = parameters.get("country")
        if country is not None and (
            not isinstance(country, str)
            or len(country) != 2
            or not country.isalpha()
        ):
            raise ValueError("country must be a two-letter ISO country code")
        limit = parameters.get("limit", 20)
        offset = parameters.get("offset", 0)
        if (
            isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 300
            or isinstance(offset, bool) or not isinstance(offset, int) or offset < 0
            or offset + limit > 100_000
        ):
            raise ValueError("GBIF paging must use limit 1..300 and offset + limit <= 100000")

    if connector_id == "nasa-cmr-search":
        page_size = parameters.get("page_size", 20)
        if (
            isinstance(page_size, bool)
            or not isinstance(page_size, int)
            or not 1 <= page_size <= 2000
        ):
            raise ValueError("NASA CMR page_size must be between 1 and 2000")


def _commercial_rights_preflight(connector_id: str, purpose: str) -> None:
    if purpose == "research_noncommercial":
        return
    policy = CONNECTORS[connector_id]["usage_policy"]
    if policy == "free_api_noncommercial_only":
        raise PermissionError(
            "The configured Open-Meteo free endpoint is non-commercial only. "
            "GGE has no verified commercial endpoint authorization; no request was made."
        )
    if policy == "record_and_publisher_terms_required":
        raise PermissionError(
            "GBIF records carry publisher-selected licences and attribution obligations. "
            "A caller-declared licence is not verification; GGE has no trusted rights "
            "resolver for commercial use, so the request was blocked before network access."
        )
    raise PermissionError(
        "NASA CMR granules require collection-specific rights review. GGE has no trusted "
        "collection licence resolver for commercial use, so the request was blocked "
        "before network access."
    )


def _read_bounded_json(client: httpx.Client, url: str, parameters: dict) -> tuple[dict, bytes, dict]:
    with client.stream("GET", url, params=parameters) as response:
        response.raise_for_status()
        content_length = response.headers.get("content-length")
        if content_length is not None:
            try:
                if int(content_length) > MAX_RESPONSE_BYTES:
                    raise ValueError("Provider response exceeds the 10 MiB limit")
            except ValueError as exc:
                if str(exc) == "Provider response exceeds the 10 MiB limit":
                    raise
                raise ValueError("Provider returned an invalid Content-Length") from exc

        body = bytearray()
        for chunk in response.iter_bytes():
            if len(body) + len(chunk) > MAX_RESPONSE_BYTES:
                raise ValueError("Provider response exceeds the 10 MiB limit")
            body.extend(chunk)

        try:
            payload = json.loads(body)
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise ValueError("Provider response was not valid JSON") from exc
        if not isinstance(payload, dict):
            raise ValueError("Provider response must be a JSON object")
        metadata = {
            "http_status": response.status_code,
            "content_type": response.headers.get("content-type"),
            "response_bytes": len(body),
        }
        return payload, bytes(body), metadata


def _response_rights(connector_id: str, payload: dict) -> dict:
    if connector_id == "gbif-occurrences":
        records = payload.get("results", [])
        if not isinstance(records, list):
            raise ValueError("GBIF response results must be an array")
        licences = Counter(
            record.get("license") or "unknown"
            for record in records
            if isinstance(record, dict)
        )
        rights_holders_missing = sum(
            1 for record in records
            if isinstance(record, dict) and not record.get("rightsHolder")
        )
        return {
            "status": "record_level_rights_retained_not_independently_verified",
            "record_count": len(records),
            "licence_counts": dict(sorted(licences.items())),
            "records_missing_rights_holder": rights_holders_missing,
        }

    if connector_id == "nasa-cmr-search":
        feed = payload.get("feed", {})
        entries = feed.get("entry", []) if isinstance(feed, dict) else []
        if not isinstance(entries, list):
            raise ValueError("NASA CMR feed.entry must be an array")
        return {
            "status": "collection_specific_terms_not_resolved",
            "granule_count": len(entries),
            "collection_concept_ids": sorted({
                item.get("collection_concept_id")
                for item in entries
                if isinstance(item, dict) and item.get("collection_concept_id")
            }),
        }

    return {
        "status": "provider_published_data_licence_metadata",
        "licence": CONNECTORS[connector_id]["licence"],
    }


def fetch_provider_data(
    connector_id,
    parameters,
    purpose="research_noncommercial",
    declared_licence=None,
    timeout=20,
):
    if connector_id not in CONNECTORS:
        raise ValueError("Connector not allowlisted")
    if purpose not in {"research_noncommercial", "commercial"}:
        raise ValueError("purpose must be research_noncommercial or commercial")
    if (
        isinstance(timeout, bool)
        or not isinstance(timeout, (int, float))
        or not math.isfinite(float(timeout))
        or not 1 <= timeout <= MAX_TIMEOUT_SECONDS
    ):
        raise ValueError(f"timeout must be between 1 and {MAX_TIMEOUT_SECONDS} seconds")

    _commercial_rights_preflight(connector_id, purpose)
    _validate_parameters(connector_id, parameters)

    spec = CONNECTORS[connector_id]
    with httpx.Client(
        timeout=float(timeout),
        follow_redirects=False,
        headers={"User-Agent": "Global-GeoSpatial-Engine/0.7"},
    ) as client:
        payload, raw, response_metadata = _read_bounded_json(
            client, spec["url"], parameters
        )

    rights = _response_rights(connector_id, payload)
    return {
        "connector": connector_id,
        "domain": spec["domain"],
        "data": payload,
        "provenance": {
            "provider_url": spec["url"],
            "retrieved_at": datetime.now(timezone.utc).isoformat(),
            "sha256": hashlib.sha256(raw).hexdigest(),
            **response_metadata,
            "catalogue_licence": spec["licence"],
            "operator_declared_licence": declared_licence,
            "operator_declared_licence_verified": False,
            "rights": rights,
            "rights_gate": "noncommercial_policy_preflight_only",
            "purpose": purpose,
            "attribution_required": spec["attribution"],
            "parameters": parameters,
        },
    }
