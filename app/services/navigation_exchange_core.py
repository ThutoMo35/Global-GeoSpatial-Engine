"""Shared validation and safety primitives for navigation exchange."""
from __future__ import annotations
import json, math, re, xml.etree.ElementTree as ET
from typing import Any

MAX_DOCUMENT_BYTES = 2000000

MAX_FEATURES = 10000

MAX_POSITIONS = 50000

GPX_NS = 'http://www.topografix.com/GPX/1/1'

KML_NS = 'http://www.opengis.net/kml/2.2'

GGE_NS = 'urn:gge:navigation:1'

class NavigationExchangeError(ValueError):
    """Raised when an exchange document is invalid or exceeds safety limits."""

def _local_name(tag: str) -> str:
    return tag.rsplit('}', 1)[-1]

def _check_document_size(content: str) -> bytes:
    if not isinstance(content, str) or not content.strip():
        raise NavigationExchangeError('document content must be a non-empty string')
    raw = content.encode('utf-8')
    if len(raw) > MAX_DOCUMENT_BYTES:
        raise NavigationExchangeError('document exceeds the 2 MB exchange limit')
    return raw

def _json_loads(content: str) -> Any:
    _check_document_size(content)

    def reject_constant(value: str) -> None:
        raise NavigationExchangeError(f'non-finite JSON number is not allowed: {value}')
    try:
        return json.loads(content, parse_constant=reject_constant)
    except (json.JSONDecodeError, TypeError) as exc:
        raise NavigationExchangeError('invalid JSON exchange document') from exc

def _position(value: Any) -> list[float]:
    if not isinstance(value, (list, tuple)) or len(value) not in (2, 3):
        raise NavigationExchangeError('each position must contain longitude, latitude and optional elevation')
    if any((isinstance(item, bool) or not isinstance(item, (int, float)) for item in value)):
        raise NavigationExchangeError('coordinates must be numeric')
    try:
        coords = [float(item) for item in value]
    except (OverflowError, ValueError) as exc:
        raise NavigationExchangeError('coordinates must be finite') from exc
    if not all((math.isfinite(item) for item in coords)):
        raise NavigationExchangeError('coordinates must be finite')
    lon, lat = coords[:2]
    if not -180 <= lon <= 180 or not -90 <= lat <= 90:
        raise NavigationExchangeError('coordinates are outside WGS 84 longitude/latitude bounds')
    return coords

def _validate_geometry(geometry: Any, counter: list[int]) -> dict[str, Any] | None:
    if geometry is None:
        return None
    if not isinstance(geometry, dict):
        raise NavigationExchangeError('feature geometry must be an object or null')
    kind = geometry.get('type')
    coordinates = geometry.get('coordinates')

    def add_position(value: Any) -> list[float]:
        counter[0] += 1
        if counter[0] > MAX_POSITIONS:
            raise NavigationExchangeError('document exceeds the 50000-position limit')
        return _position(value)
    if kind == 'Point':
        normalized = add_position(coordinates)
    elif kind == 'LineString':
        if not isinstance(coordinates, list) or len(coordinates) < 2:
            raise NavigationExchangeError('LineString requires at least two positions')
        normalized = [add_position(item) for item in coordinates]
    elif kind == 'MultiLineString':
        if not isinstance(coordinates, list) or not coordinates:
            raise NavigationExchangeError('MultiLineString requires at least one line')
        normalized = []
        for line in coordinates:
            if not isinstance(line, list) or len(line) < 2:
                raise NavigationExchangeError('each MultiLineString part requires at least two positions')
            normalized.append([add_position(item) for item in line])
    else:
        raise NavigationExchangeError('only Point, LineString and MultiLineString geometries are supported')
    return {'type': kind, 'coordinates': normalized}

def _normalize_feature_collection(value: Any) -> tuple[dict[str, Any], int]:
    if not isinstance(value, dict):
        raise NavigationExchangeError('GeoJSON must be a FeatureCollection or Feature object')
    if 'crs' in value and value['crs'] is not None:
        raise NavigationExchangeError('legacy GeoJSON CRS members are not accepted; reproject to WGS 84 first')
    kind = value.get('type')
    if kind == 'Feature':
        features = [value]
    elif kind == 'FeatureCollection':
        features = value.get('features')
        if not isinstance(features, list):
            raise NavigationExchangeError('FeatureCollection features must be an array')
    else:
        raise NavigationExchangeError('GeoJSON must be a FeatureCollection or Feature object')
    if len(features) > MAX_FEATURES:
        raise NavigationExchangeError('document exceeds the 10000-feature limit')
    counter = [0]
    normalized_features: list[dict[str, Any]] = []
    for feature in features:
        if not isinstance(feature, dict) or feature.get('type') != 'Feature':
            raise NavigationExchangeError('each collection member must be a GeoJSON Feature')
        properties = feature.get('properties', {})
        if properties is not None and (not isinstance(properties, dict)):
            raise NavigationExchangeError('Feature properties must be an object or null')
        try:
            json.dumps(properties, ensure_ascii=False, allow_nan=False)
        except (TypeError, ValueError, OverflowError) as exc:
            raise NavigationExchangeError('Feature properties must contain finite JSON values') from exc
        geometry = _validate_geometry(feature.get('geometry'), counter)
        item: dict[str, Any] = {'type': 'Feature', 'geometry': geometry, 'properties': properties}
        feature_id = feature.get('id')
        if feature_id is not None:
            if isinstance(feature_id, bool) or not isinstance(feature_id, (str, int, float)):
                raise NavigationExchangeError('Feature id must be a string or number')
            if isinstance(feature_id, float) and (not math.isfinite(feature_id)):
                raise NavigationExchangeError('Feature id must be finite')
            item['id'] = feature_id
        normalized_features.append(item)
    return ({'type': 'FeatureCollection', 'features': normalized_features}, counter[0])

def _xml_root(content: str, expected: str, namespace: str) -> ET.Element:
    raw = _check_document_size(content)
    if re.search(b'<!\\s*(DOCTYPE|ENTITY)\\b', raw, flags=re.IGNORECASE):
        raise NavigationExchangeError('XML DTD and entity declarations are not accepted')
    try:
        root = ET.fromstring(raw)
    except (ET.ParseError, ValueError) as exc:
        raise NavigationExchangeError('invalid XML exchange document') from exc
    if _local_name(root.tag) != expected or not root.tag.startswith('{' + namespace + '}'):
        raise NavigationExchangeError(f'expected {expected} in the supported namespace')
    return root

def _vertical_property(values: Any, source_format: str, reference: str, altitude_mode: str | None=None) -> dict[str, Any]:
    result = {'source_format': source_format, 'unit': 'm', 'reference': reference, 'values': values}
    if altitude_mode is not None:
        result['altitude_mode'] = altitude_mode
    return result

def _iter_positions(geometry: dict[str, Any]):
    kind = geometry['type']
    coords = geometry['coordinates']
    if kind == 'Point':
        yield coords
    elif kind == 'LineString':
        yield from coords
    else:
        for line in coords:
            yield from line

def _fmt_number(value: float) -> str:
    return format(float(value), '.17g')

def _vertical_values(properties: dict[str, Any], source_format: str, geometry: dict[str, Any]) -> Any:
    observation = properties.get('gge_vertical_observations')
    if not isinstance(observation, dict) or observation.get('source_format') != source_format:
        return None
    values = observation.get('values')
    kind = geometry['type']
    expected = 1 if kind == 'Point' else len(geometry['coordinates'])
    if kind == 'MultiLineString':
        expected = [len(line) for line in geometry['coordinates']]
        valid = isinstance(values, list) and len(values) == len(expected) and all((isinstance(line, list) and len(line) == count for line, count in zip(values, expected, strict=True)))
    elif kind == 'Point':
        valid = values is None or (isinstance(values, (int, float)) and (not isinstance(values, bool)))
    else:
        valid = isinstance(values, list) and len(values) == expected
    if not valid:
        raise NavigationExchangeError('vertical observation values do not match geometry positions')

    def check(item: Any) -> None:
        if item is not None and (isinstance(item, bool) or not isinstance(item, (int, float)) or (not math.isfinite(float(item)))):
            raise NavigationExchangeError('vertical observations must be finite numeric values or null')
    if kind == 'Point':
        check(values)
    elif kind == 'MultiLineString':
        for line in values:
            for item in line:
                check(item)
    else:
        for item in values:
            check(item)
    return values
