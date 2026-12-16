import json

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.navigation_exchange import (
    NavigationExchangeError,
    export_navigation_document,
    import_navigation_document,
)

client = TestClient(app)


def sample_collection():
    return {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "id": "site-1",
                "geometry": {"type": "Point", "coordinates": [25.91, -24.65]},
                "properties": {"name": "Bokaa", "site_code": "BW-01", "quality": {"fix": "rtk"}},
            },
            {
                "type": "Feature",
                "geometry": {
                    "type": "MultiLineString",
                    "coordinates": [
                        [[25.9, -24.6], [25.91, -24.61]],
                        [[25.92, -24.62], [25.93, -24.63]],
                    ],
                },
                "properties": {"name": "survey-track", "kind": "track"},
            },
        ],
    }


@pytest.mark.parametrize("format_name", ["geojson", "gpx", "kml"])
def test_import_export_round_trip_preserves_geometry_and_properties(format_name):
    original = sample_collection()
    exported = export_navigation_document(format_name, original)
    imported = import_navigation_document(format_name, exported["content"])
    assert imported["feature_count"] == 2
    assert imported["coordinate_reference_system"] == "OGC:CRS84"
    assert imported["coordinate_order"].startswith("longitude,latitude")
    if format_name in ("gpx", "kml"):
        assert "source-tagged properties" in imported["coordinate_order"]
    actual = imported["feature_collection"]
    for expected_feature, actual_feature in zip(original["features"], actual["features"], strict=True):
        assert actual_feature["geometry"] == expected_feature["geometry"]
        assert actual_feature.get("id") == expected_feature.get("id")
        for key, value in expected_feature["properties"].items():
            assert actual_feature["properties"][key] == value



def test_gpx_route_semantics_and_schema_element_order_are_preserved():
    route = ('<gpx xmlns="http://www.topografix.com/GPX/1/1" version="1.1" creator="test">'
             '<rte><name>field-route</name><rtept lat="-24.65" lon="25.91"/>'
             '<rtept lat="-24.66" lon="25.92"/></rte></gpx>')
    imported = import_navigation_document("gpx", route)["feature_collection"]
    assert imported["features"][0]["properties"]["gge_gpx_element"] == "rte"
    exported = export_navigation_document("gpx", imported)["content"]
    assert "<rte>" in exported and "<rtept" in exported and "<trk>" not in exported

    track = {"type": "FeatureCollection", "features": [{
        "type": "Feature",
        "geometry": {"type": "LineString", "coordinates": [[25.9, -24.6], [25.91, -24.61]]},
        "properties": {"name": "track"},
    }]}
    track_xml = export_navigation_document("gpx", track)["content"]
    assert track_xml.index("<name>track</name>") < track_xml.index("<extensions>") < track_xml.index("<trkseg>")


def test_geojson_ellipsoidal_height_is_not_silently_written_as_gpx_or_kml():
    three_dimensional = {
        "type": "FeatureCollection",
        "features": [{"type": "Feature", "geometry": {"type": "Point", "coordinates": [25.91, -24.65, 950.25]}, "properties": {}}],
    }
    geojson = export_navigation_document("geojson", three_dimensional)
    assert json.loads(geojson["content"])["features"][0]["geometry"]["coordinates"][2] == 950.25
    for format_name in ("gpx", "kml"):
        with pytest.raises(NavigationExchangeError, match="vertical values use different semantics"):
            export_navigation_document(format_name, three_dimensional)


def test_gpx_vertical_observations_and_feature_id_are_preserved_without_datum_conversion():
    gpx = ('<?xml version="1.0"?><gpx xmlns="http://www.topografix.com/GPX/1/1" '
           'xmlns:gge="urn:gge:navigation:1" version="1.1" creator="test">'
           '<wpt lat="-24.65" lon="25.91"><ele>950.25</ele><extensions>'
           '<gge:properties>{"properties":{"name":"Bokaa"},"id":"site-1"}'
           '</gge:properties></extensions></wpt></gpx>')
    imported = import_navigation_document("gpx", gpx)
    feature = imported["feature_collection"]["features"][0]
    assert feature["geometry"]["coordinates"] == [25.91, -24.65]
    assert feature["id"] == "site-1"
    assert feature["properties"]["gge_vertical_observations"]["values"] == 950.25
    exported = export_navigation_document("gpx", imported["feature_collection"])
    assert "<ele>950.25</ele>" in exported["content"]


def test_kml_vertical_observations_and_feature_id_are_preserved_without_datum_conversion():
    kml = ('<?xml version="1.0"?><kml xmlns="http://www.opengis.net/kml/2.2" '
           'xmlns:gge="urn:gge:navigation:1"><Document><Placemark><name>Bokaa</name>'
           '<ExtendedData><gge:featureId>"site-1"</gge:featureId></ExtendedData>'
           '<Point><altitudeMode>absolute</altitudeMode>'
           '<coordinates>25.91,-24.65,950.25</coordinates></Point>'
           '</Placemark></Document></kml>')
    imported = import_navigation_document("kml", kml)
    feature = imported["feature_collection"]["features"][0]
    assert feature["geometry"]["coordinates"] == [25.91, -24.65]
    assert feature["id"] == "site-1"
    assert feature["properties"]["gge_vertical_observations"]["values"] == 950.25
    exported = export_navigation_document("kml", imported["feature_collection"])
    round_trip = import_navigation_document("kml", exported["content"])["feature_collection"]["features"][0]
    assert round_trip["geometry"]["coordinates"] == [25.91, -24.65]
    assert round_trip["properties"]["gge_vertical_observations"]["values"] == 950.25


def test_geojson_rejects_out_of_range_and_legacy_crs():
    bad = {"type": "Feature", "geometry": {"type": "Point", "coordinates": [200, 10]}, "properties": {}}
    with pytest.raises(NavigationExchangeError, match="outside WGS 84"):
        import_navigation_document("geojson", json.dumps(bad))
    with pytest.raises(NavigationExchangeError, match="legacy GeoJSON CRS"):
        import_navigation_document("geojson", json.dumps({"type": "FeatureCollection", "features": [], "crs": {}}))


def test_xml_rejects_dtd_and_entity_declarations():
    hostile = ('<?xml version="1.0"?><!DOCTYPE gpx [<!ENTITY x "boom">]>'
               '<gpx xmlns="http://www.topografix.com/GPX/1/1" version="1.1">&x;</gpx>')
    with pytest.raises(NavigationExchangeError, match="DTD and entity"):
        import_navigation_document("gpx", hostile)


def test_rejects_unsupported_geometry_and_non_finite_coordinates():
    polygon = {"type": "Feature", "geometry": {"type": "Polygon", "coordinates": []}, "properties": {}}
    with pytest.raises(NavigationExchangeError, match="only Point"):
        export_navigation_document("geojson", {"type": "FeatureCollection", "features": [polygon]})
    bad = {"type": "Feature", "geometry": {"type": "Point", "coordinates": [25, float("nan")]}, "properties": {}}
    with pytest.raises(NavigationExchangeError, match="finite"):
        export_navigation_document("geojson", {"type": "FeatureCollection", "features": [bad]})


def test_navigation_exchange_api_import_and_export():
    geojson = json.dumps(sample_collection())
    response = client.post("/api/v1/navigation/exchange/import", json={"format": "geojson", "content": geojson})
    assert response.status_code == 200
    imported = response.json()["feature_collection"]
    exported = client.post("/api/v1/navigation/exchange/export", json={"format": "gpx", "feature_collection": imported})
    assert exported.status_code == 200
    assert exported.json()["media_type"] == "application/gpx+xml"
    assert "<gpx" in exported.json()["content"]


def test_navigation_exchange_api_rejects_invalid_format_or_document():
    response = client.post("/api/v1/navigation/exchange/import", json={"format": "kml", "content": "<not-kml/>"})
    assert response.status_code == 422
