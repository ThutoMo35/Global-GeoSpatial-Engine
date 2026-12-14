from collections import Counter
from typing import Any

from pyproj import Geod
from shapely.geometry import shape
from shapely.validation import explain_validity

from app.models.spatial import GeoJSONFeatureCollection, SpatialSummary

_GEOD = Geod(ellps="WGS84")


class SpatialValidationError(ValueError):
    """Raised when GeoJSON geometry is invalid or coordinates are out of range."""


def _walk_coordinates(value: Any):
    if isinstance(value, (list, tuple)):
        if len(value) >= 2 and all(isinstance(v, (int, float)) for v in value[:2]):
            yield value[0], value[1]
        else:
            for item in value:
                yield from _walk_coordinates(item)


def summarize_feature_collection(
    collection: GeoJSONFeatureCollection,
) -> SpatialSummary:
    geometry_types: Counter[str] = Counter()
    all_x: list[float] = []
    all_y: list[float] = []

    for index, feature in enumerate(collection.features):
        if feature.geometry is None:
            continue

        geometry_data = feature.geometry.model_dump()
        try:
            geom = shape(geometry_data)
        except Exception as exc:
            raise SpatialValidationError(
                f"Feature {index}: geometry could not be parsed ({exc})."
            ) from exc

        if geom.is_empty:
            raise SpatialValidationError(f"Feature {index}: empty geometry is not allowed.")
        if not geom.is_valid:
            raise SpatialValidationError(
                f"Feature {index}: invalid geometry: {explain_validity(geom)}"
            )

        for lon, lat in _walk_coordinates(feature.geometry.coordinates):
            if not (-180 <= lon <= 180 and -90 <= lat <= 90):
                raise SpatialValidationError(
                    f"Feature {index}: coordinate [{lon}, {lat}] is outside WGS84 bounds."
                )
            all_x.append(float(lon))
            all_y.append(float(lat))

        geometry_types[geom.geom_type] += 1

    bbox = None
    if all_x and all_y:
        bbox = [min(all_x), min(all_y), max(all_x), max(all_y)]

    return SpatialSummary(
        feature_count=len(collection.features),
        geometry_types=sorted(geometry_types.keys()),
        bbox_wgs84=bbox,
    )


def geodesic_area_m2(geojson_geometry: dict[str, Any]) -> float:
    """Return ellipsoidal area in square metres for a WGS84 GeoJSON geometry."""
    geom = shape(geojson_geometry)
    if geom.is_empty or not geom.is_valid:
        raise SpatialValidationError("A non-empty, valid geometry is required.")
    area, _ = _GEOD.geometry_area_perimeter(geom)
    return abs(float(area))


def geodesic_distance_m(lon1: float, lat1: float, lon2: float, lat2: float) -> float:
    """Return WGS84 ellipsoidal distance in metres between two lon/lat points."""
    for lon, lat in ((lon1, lat1), (lon2, lat2)):
        if not (-180 <= lon <= 180 and -90 <= lat <= 90):
            raise SpatialValidationError("Longitude/latitude is outside WGS84 bounds.")
    _, _, distance = _GEOD.inv(lon1, lat1, lon2, lat2)
    return abs(float(distance))
