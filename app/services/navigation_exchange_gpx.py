"""GPX 1.1 reader and writer."""
from __future__ import annotations
import json, math, xml.etree.ElementTree as ET
from typing import Any
from app.services.navigation_exchange_core import (GGE_NS, GPX_NS, MAX_FEATURES, MAX_POSITIONS, NavigationExchangeError, _local_name, _normalize_feature_collection, _position, _vertical_property, _vertical_values, _fmt_number, _xml_root)

def _properties_from_gpx(element: ET.Element) -> tuple[dict[str, Any], Any]:
    props: dict[str, Any] = {}
    feature_id = None
    for child in element:
        name = _local_name(child.tag)
        if name in {'name', 'desc', 'type'} and child.text:
            props[name] = child.text
        elif name == 'extensions':
            for extension in child:
                if extension.tag == '{' + GGE_NS + '}properties' and extension.text:
                    try:
                        decoded = json.loads(extension.text)
                    except json.JSONDecodeError as exc:
                        raise NavigationExchangeError('invalid GGE GPX properties extension') from exc
                    if not isinstance(decoded, dict):
                        raise NavigationExchangeError('GPX properties extension must contain an object')
                    if isinstance(decoded.get('properties'), dict):
                        props.update(decoded['properties'])
                        feature_id = decoded.get('id')
                    else:
                        props.update(decoded)
    return (props, feature_id)

def _gpx_point(element: ET.Element, counter: list[int]) -> tuple[list[float], float | None]:
    try:
        lon = float(element.attrib['lon'])
        lat = float(element.attrib['lat'])
    except (KeyError, ValueError) as exc:
        raise NavigationExchangeError('GPX point requires numeric lat and lon attributes') from exc
    counter[0] += 1
    if counter[0] > MAX_POSITIONS:
        raise NavigationExchangeError('document exceeds the 50000-position limit')
    coordinate = _position([lon, lat])
    elevation_text = next((x.text for x in element if _local_name(x.tag) == 'ele'), None)
    if elevation_text is None:
        return (coordinate, None)
    try:
        elevation = float(elevation_text)
    except ValueError as exc:
        raise NavigationExchangeError('GPX elevation must be numeric') from exc
    if not math.isfinite(elevation):
        raise NavigationExchangeError('GPX elevation must be finite')
    return (coordinate, elevation)

def _import_gpx(content: str) -> tuple[dict[str, Any], int]:
    root = _xml_root(content, 'gpx', GPX_NS)
    if root.attrib.get('version') != '1.1':
        raise NavigationExchangeError('only GPX 1.1 documents are supported')
    counter = [0]
    features: list[dict[str, Any]] = []
    for child in root:
        kind = _local_name(child.tag)
        if kind == 'wpt':
            coordinate, elevation = _gpx_point(child, counter)
            properties, feature_id = _properties_from_gpx(child)
            if elevation is not None:
                properties['gge_vertical_observations'] = _vertical_property(elevation, 'gpx', 'GPX ele in metres; vertical reference not transformed to the WGS 84 ellipsoid')
            feature = {'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': coordinate}, 'properties': properties}
            if feature_id is not None:
                feature['id'] = feature_id
            features.append(feature)
        elif kind == 'rte':
            points = [_gpx_point(x, counter) for x in child if _local_name(x.tag) == 'rtept']
            if len(points) < 2:
                raise NavigationExchangeError('GPX route requires at least two route points')
            properties, feature_id = _properties_from_gpx(child)
            properties["gge_gpx_element"] = "rte"
            elevations = [item[1] for item in points]
            if any((value is not None for value in elevations)):
                properties['gge_vertical_observations'] = _vertical_property(elevations, 'gpx', 'GPX ele in metres; vertical reference not transformed to the WGS 84 ellipsoid')
            feature = {'type': 'Feature', 'geometry': {'type': 'LineString', 'coordinates': [item[0] for item in points]}, 'properties': properties}
            if feature_id is not None:
                feature['id'] = feature_id
            features.append(feature)
        elif kind == 'trk':
            segments = []
            elevation_segments = []
            for segment in child:
                if _local_name(segment.tag) == 'trkseg':
                    points = [_gpx_point(x, counter) for x in segment if _local_name(x.tag) == 'trkpt']
                    if len(points) < 2:
                        raise NavigationExchangeError('each GPX track segment requires at least two points')
                    segments.append([item[0] for item in points])
                    elevation_segments.append([item[1] for item in points])
            if not segments:
                raise NavigationExchangeError('GPX track requires at least one track segment')
            properties, feature_id = _properties_from_gpx(child)
            properties["gge_gpx_element"] = "trk"
            has_elevation = any((value is not None for segment in elevation_segments for value in segment))
            if has_elevation:
                vertical_values = elevation_segments[0] if len(segments) == 1 else elevation_segments
                properties['gge_vertical_observations'] = _vertical_property(vertical_values, 'gpx', 'GPX ele in metres; vertical reference not transformed to the WGS 84 ellipsoid')
            geometry = {'type': 'LineString', 'coordinates': segments[0]} if len(segments) == 1 else {'type': 'MultiLineString', 'coordinates': segments}
            feature = {'type': 'Feature', 'geometry': geometry, 'properties': properties}
            if feature_id is not None:
                feature['id'] = feature_id
            features.append(feature)
    if len(features) > MAX_FEATURES:
        raise NavigationExchangeError('document exceeds the 10000-feature limit')
    collection, _ = _normalize_feature_collection({'type': 'FeatureCollection', 'features': features})
    return (collection, counter[0])

def _append_gpx_properties(parent: ET.Element, properties: dict[str, Any], feature_id: Any=None) -> None:
    for key in ('name', 'desc', 'type'):
        if properties.get(key) is not None:
            ET.SubElement(parent, f'{{{GPX_NS}}}{key}').text = str(properties[key])
    extensions = ET.SubElement(parent, f'{{{GPX_NS}}}extensions')
    node = ET.SubElement(extensions, f'{{{GGE_NS}}}properties')
    node.text = json.dumps({'properties': properties, 'id': feature_id}, ensure_ascii=False, allow_nan=False, separators=(',', ':'))

def _gpx_point_element(parent: ET.Element, tag: str, point: list[float], elevation: float | None=None) -> ET.Element:
    node = ET.SubElement(parent, f'{{{GPX_NS}}}{tag}', {'lat': _fmt_number(point[1]), 'lon': _fmt_number(point[0])})
    if elevation is None and len(point) == 3:
        raise NavigationExchangeError('GeoJSON ellipsoidal height cannot be written as GPX elevation without a vertical datum transformation')
    if elevation is not None:
        ET.SubElement(node, f'{{{GPX_NS}}}ele').text = _fmt_number(elevation)
    return node

def _export_gpx(collection: dict[str, Any]) -> str:
    ET.register_namespace('', GPX_NS)
    ET.register_namespace('gge', GGE_NS)
    root = ET.Element(f'{{{GPX_NS}}}gpx', {'version': '1.1', 'creator': 'Global GeoSpatial Engine'})
    for feature in collection['features']:
        geometry = feature['geometry']
        if geometry is None:
            raise NavigationExchangeError('GPX export cannot represent null geometries')
        properties = feature.get('properties') or {}
        kind = geometry['type']
        vertical = _vertical_values(properties, 'gpx', geometry)
        if kind == 'Point':
            node = _gpx_point_element(root, 'wpt', geometry['coordinates'], vertical)
            _append_gpx_properties(node, properties, feature.get('id'))
            continue

        is_route = kind == 'LineString' and properties.get('gge_gpx_element') == 'rte'
        node = ET.SubElement(root, f'{{{GPX_NS}}}rte' if is_route else f'{{{GPX_NS}}}trk')
        _append_gpx_properties(node, properties, feature.get('id'))
        if is_route:
            elevations = vertical if vertical is not None else []
            for index, point in enumerate(geometry['coordinates']):
                elevation = elevations[index] if elevations else None
                _gpx_point_element(node, 'rtept', point, elevation)
            continue

        segments = [geometry['coordinates']] if kind == 'LineString' else geometry['coordinates']
        vertical_segments = [vertical] if kind == 'LineString' and vertical is not None else vertical
        if vertical is None:
            vertical_segments = [[] for _ in segments]
        for segment_index, segment in enumerate(segments):
            track_segment = ET.SubElement(node, f'{{{GPX_NS}}}trkseg')
            elevations = vertical_segments[segment_index] if vertical_segments and segment_index < len(vertical_segments) else []
            for point_index, point in enumerate(segment):
                elevation = elevations[point_index] if elevations else None
                _gpx_point_element(track_segment, 'trkpt', point, elevation)
    return ET.tostring(root, encoding='unicode', xml_declaration=True)
