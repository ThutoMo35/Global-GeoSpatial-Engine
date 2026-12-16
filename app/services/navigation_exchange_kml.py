"""KML 2.2 reader and writer."""
from __future__ import annotations
import json, math, xml.etree.ElementTree as ET
from typing import Any
from app.services.navigation_exchange_core import (GGE_NS, KML_NS, MAX_FEATURES, MAX_POSITIONS, NavigationExchangeError, _local_name, _normalize_feature_collection, _position, _vertical_property, _vertical_values, _fmt_number, _xml_root)

def _parse_kml_coordinates(text: str | None, counter: list[int]) -> tuple[list[list[float]], list[float | None]]:
    if not text or not text.strip():
        raise NavigationExchangeError('KML geometry has no coordinates')
    points = []
    elevations: list[float | None] = []
    for token in text.split():
        parts = token.split(',')
        if len(parts) not in (2, 3):
            raise NavigationExchangeError('KML coordinate must be longitude,latitude[,elevation]')
        try:
            values = [float(part) for part in parts]
        except ValueError as exc:
            raise NavigationExchangeError('KML coordinates must be numeric') from exc
        counter[0] += 1
        if counter[0] > MAX_POSITIONS:
            raise NavigationExchangeError('document exceeds the 50000-position limit')
        points.append(_position(values[:2]))
        elevation = values[2] if len(values) == 3 else None
        if elevation is not None and (not math.isfinite(elevation)):
            raise NavigationExchangeError('KML elevation must be finite')
        elevations.append(elevation)
    return (points, elevations)

def _kml_geometry(element: ET.Element, counter: list[int]) -> tuple[dict[str, Any], Any, str | None]:
    kind = _local_name(element.tag)
    altitude_mode = next((x.text for x in element if _local_name(x.tag) == 'altitudeMode'), None)
    if altitude_mode is not None and altitude_mode not in {'clampToGround', 'relativeToGround', 'absolute'}:
        raise NavigationExchangeError('unsupported KML altitudeMode')
    if kind == 'Point':
        coords, elevations = _parse_kml_coordinates(next((x.text for x in element if _local_name(x.tag) == 'coordinates'), None), counter)
        if len(coords) != 1:
            raise NavigationExchangeError('KML Point must contain exactly one coordinate')
        return ({'type': 'Point', 'coordinates': coords[0]}, elevations[0], altitude_mode or 'clampToGround')
    if kind == 'LineString':
        coords, elevations = _parse_kml_coordinates(next((x.text for x in element if _local_name(x.tag) == 'coordinates'), None), counter)
        if len(coords) < 2:
            raise NavigationExchangeError('KML LineString requires at least two coordinates')
        return ({'type': 'LineString', 'coordinates': coords}, elevations, altitude_mode or 'clampToGround')
    if kind == 'MultiGeometry':
        children = list(element)
        if not children or any((_local_name(x.tag) != 'LineString' for x in children)):
            raise NavigationExchangeError('only homogeneous KML MultiGeometry LineStrings are supported')
        parsed = [_kml_geometry(x, counter) for x in children]
        modes = {item[2] for item in parsed}
        if len(modes) > 1:
            raise NavigationExchangeError('MultiGeometry parts must use one altitude mode')
        return ({'type': 'MultiLineString', 'coordinates': [item[0]['coordinates'] for item in parsed]}, [item[1] for item in parsed], next(iter(modes)))
    raise NavigationExchangeError('KML supports Point, LineString and MultiGeometry LineStrings in this exchange profile')

def _import_kml(content: str) -> tuple[dict[str, Any], int]:
    root = _xml_root(content, 'kml', KML_NS)
    counter = [0]
    features: list[dict[str, Any]] = []
    for placemark in (x for x in root.iter() if _local_name(x.tag) == 'Placemark'):
        geometry_element = next((x for x in placemark if _local_name(x.tag) in {'Point', 'LineString', 'MultiGeometry'}), None)
        if geometry_element is None:
            continue
        properties: dict[str, Any] = {}
        feature_id = None
        for child in placemark:
            name = _local_name(child.tag)
            if name in {'name', 'description'} and child.text:
                properties[name] = child.text
            elif name == 'ExtendedData':
                for data in child:
                    if data.tag == '{' + GGE_NS + '}featureId' and data.text:
                        try:
                            feature_id = json.loads(data.text)
                        except json.JSONDecodeError as exc:
                            raise NavigationExchangeError('invalid GGE KML feature id') from exc
                    elif _local_name(data.tag) == 'Data':
                        key = data.attrib.get('name')
                        value = next((x.text for x in data if _local_name(x.tag) == 'value'), None)
                        if key and value is not None:
                            try:
                                properties[key] = json.loads(value)
                            except json.JSONDecodeError:
                                properties[key] = value
        geometry, vertical_values, altitude_mode = _kml_geometry(geometry_element, counter)
        if geometry['type'] == 'Point':
            flattened = [vertical_values]
        elif geometry['type'] == 'MultiLineString':
            flattened = [value for segment in vertical_values for value in segment]
        else:
            flattened = vertical_values or []
        if any((value is not None for value in flattened)):
            properties['gge_vertical_observations'] = _vertical_property(vertical_values, 'kml', 'KML altitude; interpreted by altitudeMode', altitude_mode)
        feature = {'type': 'Feature', 'geometry': geometry, 'properties': properties}
        if feature_id is not None:
            feature['id'] = feature_id
        features.append(feature)
        if len(features) > MAX_FEATURES:
            raise NavigationExchangeError('document exceeds the 10000-feature limit')
    collection, _ = _normalize_feature_collection({'type': 'FeatureCollection', 'features': features})
    return (collection, counter[0])

def _kml_coordinates(points: list[list[float]], elevations: list[float | None] | None=None) -> str:
    tokens = []
    for index, point in enumerate(points):
        values = list(point)
        if elevations is not None and index < len(elevations) and (elevations[index] is not None):
            values.append(float(elevations[index]))
        elif len(values) == 3:
            raise NavigationExchangeError('GeoJSON ellipsoidal height cannot be written as KML altitude without a vertical datum transformation')
        tokens.append(','.join((_fmt_number(value) for value in values)))
    return ' '.join(tokens)

def _export_kml(collection: dict[str, Any]) -> str:
    ET.register_namespace('', KML_NS)
    ET.register_namespace('gge', GGE_NS)
    root = ET.Element(f'{{{KML_NS}}}kml')
    document = ET.SubElement(root, f'{{{KML_NS}}}Document')
    for feature in collection['features']:
        geometry = feature['geometry']
        if geometry is None:
            raise NavigationExchangeError('KML export cannot represent null geometries')
        properties = feature.get('properties') or {}
        placemark = ET.SubElement(document, f'{{{KML_NS}}}Placemark')
        if 'name' in properties:
            ET.SubElement(placemark, f'{{{KML_NS}}}name').text = str(properties['name'])
        if 'description' in properties:
            ET.SubElement(placemark, f'{{{KML_NS}}}description').text = str(properties['description'])
        extended = ET.SubElement(placemark, f'{{{KML_NS}}}ExtendedData')
        for key, value in properties.items():
            data = ET.SubElement(extended, f'{{{KML_NS}}}Data', {'name': str(key)})
            ET.SubElement(data, f'{{{KML_NS}}}value').text = json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(',', ':'))
        if feature.get('id') is not None:
            ET.SubElement(extended, f'{{{GGE_NS}}}featureId').text = json.dumps(feature['id'], ensure_ascii=False, allow_nan=False)
        kind = geometry['type']
        vertical = _vertical_values(properties, 'kml', geometry)
        altitude_mode = None
        observation = properties.get('gge_vertical_observations')
        if isinstance(observation, dict) and observation.get('source_format') == 'kml':
            altitude_mode = observation.get('altitude_mode')
            if altitude_mode not in {'clampToGround', 'relativeToGround', 'absolute'}:
                raise NavigationExchangeError('unsupported stored KML altitudeMode')
        if kind == 'Point':
            point = ET.SubElement(placemark, f'{{{KML_NS}}}Point')
            if vertical is not None and altitude_mode:
                ET.SubElement(point, f'{{{KML_NS}}}altitudeMode').text = altitude_mode
            ET.SubElement(point, f'{{{KML_NS}}}coordinates').text = _kml_coordinates([geometry['coordinates']], [vertical] if vertical is not None else None)
        elif kind == 'LineString':
            line = ET.SubElement(placemark, f'{{{KML_NS}}}LineString')
            if vertical is not None and altitude_mode:
                ET.SubElement(line, f'{{{KML_NS}}}altitudeMode').text = altitude_mode
            ET.SubElement(line, f'{{{KML_NS}}}coordinates').text = _kml_coordinates(geometry['coordinates'], vertical)
        else:
            multi = ET.SubElement(placemark, f'{{{KML_NS}}}MultiGeometry')
            for index, segment in enumerate(geometry['coordinates']):
                line = ET.SubElement(multi, f'{{{KML_NS}}}LineString')
                if vertical is not None and altitude_mode:
                    ET.SubElement(line, f'{{{KML_NS}}}altitudeMode').text = altitude_mode
                elevations = vertical[index] if vertical is not None else None
                ET.SubElement(line, f'{{{KML_NS}}}coordinates').text = _kml_coordinates(segment, elevations)
    return ET.tostring(root, encoding='unicode', xml_declaration=True)
