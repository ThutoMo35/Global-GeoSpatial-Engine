"""Metadata-only validation for offline map package manifests.

This module does not download tiles, read local files, execute a routing engine,
or verify provider licensing. It prevents a manifest from being mistaken for
proof that an offline navigation package is ready for use.
"""

from __future__ import annotations

import math
import re
from datetime import datetime, timedelta, timezone
from pathlib import PurePosixPath, PureWindowsPath
from typing import Any

_SCHEMA_VERSION = "1.0.0"
_ALLOWED_ENGINES = {"osrm", "valhalla", "graphhopper"}
_ALLOWED_PROFILES = {"car", "bicycle", "foot", "truck", "motorcycle"}
_SHA256_RE = re.compile(r"^[0-9a-fA-F]{64}$")
_PACKAGE_ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{0,63}$")
_MEDIA_TYPE_RE = re.compile(r"^[a-z0-9][a-z0-9.+-]*/[a-z0-9][a-z0-9.+-]*$")
_MAX_ASSETS = 10_000
_MAX_SOURCES = 100
_MAX_ASSET_BYTES = 2 * 1024**3
_MAX_PACKAGE_BYTES = 20 * 1024**3
_MAX_OFFLINE_AGE_DAYS = 3_650
_FUTURE_CLOCK_TOLERANCE = timedelta(minutes=5)


class OfflineManifestError(ValueError):
    """Raised when an offline package manifest violates the contract."""


def _non_empty_string(value: Any, field: str, limit: int = 256) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise OfflineManifestError(
            f"{field} must be a non-empty string of at most {limit} characters"
        )
    if any(ord(character) < 32 for character in value):
        raise OfflineManifestError(f"{field} must not contain control characters")
    return value.strip()


def _parse_timestamp(value: Any, field: str) -> datetime:
    if not isinstance(value, str) or len(value) > 40:
        raise OfflineManifestError(f"{field} must be an ISO-8601 timestamp with a timezone")
    try:
        parsed = datetime.fromisoformat(
            value[:-1] + "+00:00" if value.endswith("Z") else value
        )
    except ValueError as exc:
        raise OfflineManifestError(
            f"{field} must be an ISO-8601 timestamp with a timezone"
        ) from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise OfflineManifestError(f"{field} must include a timezone offset")
    return parsed.astimezone(timezone.utc)


def _sha256(value: Any, field: str) -> str:
    if not isinstance(value, str) or not _SHA256_RE.fullmatch(value):
        raise OfflineManifestError(f"{field} must be a 64-character SHA-256 hex digest")
    return value.lower()


def _validate_bbox(value: Any) -> list[float]:
    if not isinstance(value, list) or len(value) != 4:
        raise OfflineManifestError("region.bbox must be [west, south, east, north]")
    if any(isinstance(item, bool) or not isinstance(item, (int, float)) for item in value):
        raise OfflineManifestError("region.bbox coordinates must be finite numbers")
    west, south, east, north = (float(item) for item in value)
    if not all(math.isfinite(item) for item in (west, south, east, north)):
        raise OfflineManifestError("region.bbox coordinates must be finite numbers")
    if not (-180 <= west <= 180 and -180 <= east <= 180):
        raise OfflineManifestError("region.bbox longitude must be within [-180, 180]")
    if not (-90 <= south <= 90 and -90 <= north <= 90):
        raise OfflineManifestError("region.bbox latitude must be within [-90, 90]")
    if west >= east or south >= north:
        raise OfflineManifestError("region.bbox must have west < east and south < north")
    return [west, south, east, north]


def _validate_asset_path(value: Any) -> str:
    path = _non_empty_string(value, "asset.path", limit=512)
    if "\\" in path or ":" in path or path.startswith("/") or "\x00" in path:
        raise OfflineManifestError("asset.path must be a safe relative POSIX path")
    parts = path.split("/")
    if any(part in {"", ".", ".."} for part in parts):
        raise OfflineManifestError("asset.path must not contain empty, '.' or '..' segments")
    if PurePosixPath(path).is_absolute() or PureWindowsPath(path).is_absolute():
        raise OfflineManifestError("asset.path must be relative")
    return path


def _validate_assets(value: Any) -> tuple[int, int]:
    if not isinstance(value, list) or not value or len(value) > _MAX_ASSETS:
        raise OfflineManifestError(f"assets must contain between 1 and {_MAX_ASSETS} entries")
    paths: set[str] = set()
    total_bytes = 0
    for index, asset in enumerate(value):
        prefix = f"assets[{index}]"
        if not isinstance(asset, dict):
            raise OfflineManifestError(f"{prefix} must be an object")
        path = _validate_asset_path(asset.get("path"))
        normalized_path = path.casefold()
        if normalized_path in paths:
            raise OfflineManifestError(
                "asset paths must be unique, including case-insensitive duplicates"
            )
        paths.add(normalized_path)
        media_type = _non_empty_string(
            asset.get("media_type"), f"{prefix}.media_type", limit=128
        ).lower()
        if not _MEDIA_TYPE_RE.fullmatch(media_type):
            raise OfflineManifestError(f"{prefix}.media_type must be a valid type/subtype")
        size_bytes = asset.get("size_bytes")
        if isinstance(size_bytes, bool) or not isinstance(size_bytes, int) or size_bytes <= 0:
            raise OfflineManifestError(f"{prefix}.size_bytes must be a positive integer")
        if size_bytes > _MAX_ASSET_BYTES:
            raise OfflineManifestError(f"{prefix}.size_bytes exceeds the 2 GiB per-asset limit")
        total_bytes += size_bytes
        if total_bytes > _MAX_PACKAGE_BYTES:
            raise OfflineManifestError("assets exceed the 20 GiB declared package-size limit")
        _sha256(asset.get("sha256"), f"{prefix}.sha256")
    return len(value), total_bytes


def _validate_sources(
    value: Any, evaluation_time: datetime
) -> tuple[bool, list[dict[str, Any]], list[datetime]]:
    if not isinstance(value, list) or not value or len(value) > _MAX_SOURCES:
        raise OfflineManifestError(f"sources must contain between 1 and {_MAX_SOURCES} entries")
    all_offline_use_declared = True
    summaries: list[dict[str, Any]] = []
    updated_at_values: list[datetime] = []
    seen_ids: set[str] = set()
    for index, source in enumerate(value):
        prefix = f"sources[{index}]"
        if not isinstance(source, dict):
            raise OfflineManifestError(f"{prefix} must be an object")
        provider_id = _non_empty_string(
            source.get("provider_id"), f"{prefix}.provider_id", 128
        )
        dataset_id = _non_empty_string(source.get("dataset_id"), f"{prefix}.dataset_id", 128)
        source_key = f"{provider_id}:{dataset_id}".casefold()
        if source_key in seen_ids:
            raise OfflineManifestError("source provider_id/dataset_id pairs must be unique")
        seen_ids.add(source_key)
        dataset_version = _non_empty_string(
            source.get("dataset_version"), f"{prefix}.dataset_version", 128
        )
        licence_id = _non_empty_string(source.get("licence_id"), f"{prefix}.licence_id", 128)
        attribution = _non_empty_string(
            source.get("attribution"), f"{prefix}.attribution", 512
        )
        source_updated_at = _parse_timestamp(
            source.get("source_updated_at"), f"{prefix}.source_updated_at"
        )
        retrieved_at = _parse_timestamp(source.get("retrieved_at"), f"{prefix}.retrieved_at")
        if (
            source_updated_at > evaluation_time + _FUTURE_CLOCK_TOLERANCE
            or retrieved_at > evaluation_time + _FUTURE_CLOCK_TOLERANCE
        ):
            raise OfflineManifestError(f"{prefix} contains a timestamp too far in the future")
        offline_use_allowed = source.get("offline_use_allowed")
        redistribution_allowed = source.get("redistribution_allowed")
        if not isinstance(offline_use_allowed, bool) or not isinstance(
            redistribution_allowed, bool
        ):
            raise OfflineManifestError(
                f"{prefix}.offline_use_allowed and redistribution_allowed must be booleans"
            )
        all_offline_use_declared = all_offline_use_declared and offline_use_allowed
        updated_at_values.append(source_updated_at)
        summaries.append(
            {
                "provider_id": provider_id,
                "dataset_id": dataset_id,
                "dataset_version": dataset_version,
                "licence_id": licence_id,
                "attribution": attribution,
                "offline_use_allowed": offline_use_allowed,
                "redistribution_allowed": redistribution_allowed,
                "source_updated_at": source_updated_at.isoformat(),
                "retrieved_at": retrieved_at.isoformat(),
            }
        )
    return all_offline_use_declared, summaries, updated_at_values


def validate_offline_package_manifest(
    manifest: dict[str, Any], *, now: datetime | None = None
) -> dict[str, Any]:
    """Validate manifest metadata and assess freshness without claiming readiness.

    Hashes are checked for syntax only. Asset bytes, source rights, graph-engine
    compatibility and route correctness are deliberately not verified.
    """
    if not isinstance(manifest, dict):
        raise OfflineManifestError("manifest must be an object")
    if manifest.get("schema_version") != _SCHEMA_VERSION:
        raise OfflineManifestError(f"schema_version must be {_SCHEMA_VERSION}")

    package_id = _non_empty_string(manifest.get("package_id"), "package_id", 64)
    if not _PACKAGE_ID_RE.fullmatch(package_id):
        raise OfflineManifestError(
            "package_id must use lowercase letters, digits, '.', '_' or '-'"
        )

    evaluation_time = now or datetime.now(timezone.utc)
    if evaluation_time.tzinfo is None or evaluation_time.utcoffset() is None:
        raise OfflineManifestError("evaluation time must be timezone-aware")
    evaluation_time = evaluation_time.astimezone(timezone.utc)

    created_at = _parse_timestamp(manifest.get("created_at"), "created_at")
    expires_at = _parse_timestamp(manifest.get("expires_at"), "expires_at")
    if created_at > evaluation_time + _FUTURE_CLOCK_TOLERANCE:
        raise OfflineManifestError("created_at is too far in the future")
    if expires_at <= created_at:
        raise OfflineManifestError("expires_at must be later than created_at")

    max_age_days = manifest.get("max_offline_age_days")
    if (
        isinstance(max_age_days, bool)
        or not isinstance(max_age_days, int)
        or not 1 <= max_age_days <= _MAX_OFFLINE_AGE_DAYS
    ):
        raise OfflineManifestError(
            f"max_offline_age_days must be an integer from 1 to {_MAX_OFFLINE_AGE_DAYS}"
        )

    region = manifest.get("region")
    if not isinstance(region, dict):
        raise OfflineManifestError("region must be an object")
    region_name = _non_empty_string(region.get("name"), "region.name", 128)
    bbox = _validate_bbox(region.get("bbox"))

    engine = manifest.get("routing_engine")
    if not isinstance(engine, dict):
        raise OfflineManifestError("routing_engine must be an object")
    engine_id = _non_empty_string(engine.get("id"), "routing_engine.id", 32).lower()
    if engine_id not in _ALLOWED_ENGINES:
        raise OfflineManifestError("routing_engine.id must be osrm, valhalla or graphhopper")
    engine_version = _non_empty_string(engine.get("version"), "routing_engine.version", 64)
    profile = _non_empty_string(engine.get("profile"), "routing_engine.profile", 32).lower()
    if profile not in _ALLOWED_PROFILES:
        raise OfflineManifestError(
            "routing_engine.profile is not supported by the manifest contract"
        )
    graph_built_at = _parse_timestamp(
        engine.get("graph_built_at"), "routing_engine.graph_built_at"
    )
    graph_sha256 = _sha256(engine.get("graph_sha256"), "routing_engine.graph_sha256")
    if graph_built_at > evaluation_time + _FUTURE_CLOCK_TOLERANCE:
        raise OfflineManifestError("routing_engine.graph_built_at is too far in the future")

    asset_count, declared_asset_bytes = _validate_assets(manifest.get("assets"))
    offline_use_declared, source_summaries, source_updated_at_values = _validate_sources(
        manifest.get("sources"), evaluation_time
    )

    stale_reasons: list[str] = []
    package_age_days = max(0.0, (evaluation_time - created_at).total_seconds() / 86_400)
    graph_age_days = max(0.0, (evaluation_time - graph_built_at).total_seconds() / 86_400)
    if package_age_days > max_age_days:
        stale_reasons.append("package_manifest_exceeds_max_offline_age")
    if graph_age_days > max_age_days:
        stale_reasons.append("routing_graph_exceeds_max_offline_age")
    oldest_source_age_days = 0.0
    for source_updated_at in source_updated_at_values:
        source_age_days = max(
            0.0, (evaluation_time - source_updated_at).total_seconds() / 86_400
        )
        oldest_source_age_days = max(oldest_source_age_days, source_age_days)
    if oldest_source_age_days > max_age_days:
        stale_reasons.append("one_or_more_source_datasets_exceed_max_offline_age")

    if expires_at <= evaluation_time:
        freshness_status = "expired"
        stale_reasons.insert(0, "package_expiry_reached")
    elif stale_reasons:
        freshness_status = "stale"
    else:
        freshness_status = "fresh"

    rights_status = (
        "declared_offline_use_permitted_unverified"
        if offline_use_declared
        else "blocked_or_unknown"
    )
    warnings = [
        "Licence identifiers and offline-use declarations are operator-supplied and unverified.",
        "Asset SHA-256 values are syntax-checked only; local asset bytes are not read or hashed.",
        "No routing engine is executed and no route correctness or road restriction is verified.",
    ]
    if not offline_use_declared:
        warnings.append("At least one source does not declare offline use as permitted.")

    return {
        "validation_status": "metadata_valid",
        "schema_version": _SCHEMA_VERSION,
        "package_id": package_id,
        "region": {"name": region_name, "bbox": bbox, "crs": "OGC:CRS84"},
        "routing_engine": {
            "id": engine_id,
            "version": engine_version,
            "profile": profile,
            "graph_built_at": graph_built_at.isoformat(),
            "graph_sha256": graph_sha256,
        },
        "freshness": {
            "status": freshness_status,
            "evaluated_at": evaluation_time.isoformat(),
            "created_at": created_at.isoformat(),
            "expires_at": expires_at.isoformat(),
            "max_offline_age_days": max_age_days,
            "package_age_days": round(package_age_days, 3),
            "routing_graph_age_days": round(graph_age_days, 3),
            "oldest_source_age_days": round(oldest_source_age_days, 3),
            "reasons": stale_reasons,
        },
        "rights": {
            "status": rights_status,
            "source_count": len(source_summaries),
            "sources": source_summaries,
        },
        "integrity": {
            "status": "not_verified",
            "asset_count": asset_count,
            "declared_asset_bytes": declared_asset_bytes,
            "hash_syntax_checked": True,
            "asset_bytes_hashed": False,
        },
        "offline_route_ready": False,
        "warnings": warnings,
    }
