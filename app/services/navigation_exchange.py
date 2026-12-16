"""Bounded GPX, GeoJSON and KML exchange using WGS 84 longitude/latitude."""
from __future__ import annotations

import json
from typing import Any

from app.services.navigation_exchange_core import (
    NavigationExchangeError,
    _check_document_size,
    _iter_positions,
    _json_loads,
    _normalize_feature_collection,
)
from app.services.navigation_exchange_gpx import _export_gpx, _import_gpx
from app.services.navigation_exchange_kml import _export_kml, _import_kml


def import_navigation_document(format: str, content: str) -> dict[str, Any]:
    """Import a bounded GPX 1.1, KML 2.2 or RFC 7946 GeoJSON document."""
    normalized_format = format.lower().strip() if isinstance(format, str) else ""
    if normalized_format == "geojson":
        collection, positions = _normalize_feature_collection(_json_loads(content))
    elif normalized_format == "gpx":
        collection, positions = _import_gpx(content)
    elif normalized_format == "kml":
        collection, positions = _import_kml(content)
    else:
        raise NavigationExchangeError("format must be geojson, gpx or kml")
    return {
        "format": normalized_format,
        "feature_collection": collection,
        "feature_count": len(collection["features"]),
        "position_count": positions,
        "coordinate_reference_system": "OGC:CRS84",
        "coordinate_order": "longitude,latitude[,WGS84_ellipsoidal_height_metres]",
        "device_connected": False,
        "routing_engine_connected": False,
        "warnings": [
            "GPX/KML vertical observations are retained in explicit properties and are not silently converted to GeoJSON ellipsoidal height; styling and vendor extensions may not be preserved."
        ],
    }


def export_navigation_document(format: str, feature_collection: Any) -> dict[str, Any]:
    """Export a validated WGS 84 FeatureCollection to GPX, KML or GeoJSON."""
    normalized_format = format.lower().strip() if isinstance(format, str) else ""
    collection, _ = _normalize_feature_collection(feature_collection)
    if normalized_format in {"gpx", "kml"}:
        for feature in collection["features"]:
            geometry = feature["geometry"]
            if geometry is not None and any(
                len(point) == 3 for point in _iter_positions(geometry)
            ):
                raise NavigationExchangeError(
                    "GeoJSON third coordinates are WGS 84 ellipsoidal heights; "
                    "GPX/KML vertical values use different semantics and require "
                    "an explicit datum transformation"
                )
    if normalized_format == "geojson":
        content = json.dumps(
            collection, ensure_ascii=False, allow_nan=False, indent=2
        )
        media_type = "application/geo+json"
    elif normalized_format == "gpx":
        content = _export_gpx(collection)
        media_type = "application/gpx+xml"
    elif normalized_format == "kml":
        content = _export_kml(collection)
        media_type = "application/vnd.google-earth.kml+xml"
    else:
        raise NavigationExchangeError("format must be geojson, gpx or kml")
    _check_document_size(content)
    return {
        "format": normalized_format,
        "media_type": media_type,
        "content": content,
        "feature_count": len(collection["features"]),
        "coordinate_reference_system": "OGC:CRS84",
        "coordinate_order": "longitude,latitude[,ellipsoidal_height_metres]",
    }
