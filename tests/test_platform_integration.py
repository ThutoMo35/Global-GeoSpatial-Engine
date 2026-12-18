"""Cross-module smoke tests for application wiring and static catalogues."""
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from fastapi.testclient import TestClient
from app.main import app

client=TestClient(app)
ROOT=Path(__file__).resolve().parents[1]

def test_all_core_routers_are_mounted():
 paths=set(app.openapi()["paths"])
 expected={"/health","/api/v1/info","/api/v1/connectivity/catalogue",
  "/api/v1/cbnrm/catalogue","/api/v1/earth-intelligence/catalogue",
  "/api/v1/environmental-health/providers","/api/v1/fluid-dynamics/formulae","/api/v1/geoscience/formulae",
  "/api/v1/geoscience/hypotheses","/api/v1/reengineering/cycle",
  "/api/v1/science/processes","/api/v1/devices/discover",
  "/api/v1/maps/layers/{layer}/features","/api/v1/ecology/processes","/api/v1/ecology/diversity","/api/v1/ecology/feasibility","/api/v1/data/transform","/api/v1/science/soil-tests/catalogue","/api/v1/science/water-composition/catalogue","/api/v1/knowledge/catalogue","/api/v1/knowledge/search","/api/v1/navigation/offline/packages/validate",
  "/api/v1/images/capabilities", "/api/v1/images/generate",
  "/api/v1/images/{asset_id}/metadata", "/api/v1/images/{asset_id}/download"}
 assert expected <= paths

def test_platform_health_and_openapi_are_available():
 assert client.get("/health").json()["status"]=="ok"
 schema=client.get("/openapi.json")
 assert schema.status_code==200
 assert "/api/v1/fluid-dynamics/dimensionless" in schema.json()["paths"]
 assert "/api/v1/geoscience/groundwater/darcy" in schema.json()["paths"]
 assert "/api/v1/science/observations/ingest" in schema.json()["paths"]
 assert "/api/v1/maps/layers/{layer}/features" in schema.json()["paths"]
 assert "/api/v1/ecology/feasibility" in schema.json()["paths"]
 assert "/api/v1/data/transform" in schema.json()["paths"]
 assert "/api/v1/science/soil-tests/ingest" in schema.json()["paths"]
 assert "/api/v1/science/water-composition/ingest" in schema.json()["paths"]
 assert "/api/v1/science/soil-tests/derived" in schema.json()["paths"]
 assert "/api/v1/science/water-composition/derived" in schema.json()["paths"]
 assert "/api/v1/knowledge/search" in schema.json()["paths"]

def test_static_catalogues_are_valid_json():
 for path in (ROOT/"catalog/providers.json",ROOT/"config/drivers.json"):
  parsed=json.loads(path.read_text(encoding="utf-8"))
  assert isinstance(parsed,dict)

def test_core_api_catalogues_respond_without_external_network():
 for endpoint in ("/api/v1/connectivity/catalogue","/api/v1/cbnrm/catalogue",
                  "/api/v1/earth-intelligence/catalogue",
                  "/api/v1/environmental-health/providers",
                  "/api/v1/fluid-dynamics/formulae","/api/v1/science/processes","/api/v1/devices/policy",
                  "/api/v1/ecology/processes"):
  response=client.get(endpoint)
  assert response.status_code==200, (endpoint,response.text)

def test_fluid_dimensionless_endpoint_and_validation():
 ok=client.post("/api/v1/fluid-dynamics/dimensionless",json={
  "density":1000,"velocity":2,"length":.5,"dynamic_viscosity":.001})
 assert ok.status_code==200 and ok.json()["groups"]["Re"]==1_000_000
 bad=client.post("/api/v1/fluid-dynamics/dimensionless",json={
  "density":0,"velocity":2,"length":.5,"dynamic_viscosity":.001})
 assert bad.status_code==422


def test_data_transform_api():
 response=client.post("/api/v1/data/transform",json={"records":[{"x":4,"y":2},{"x":1,"y":3}],"operations":[{"op":"derive","as":"z","left":"x","right":"y","operator":"add"},{"op":"sort","field":"z","descending":True}]})
 assert response.status_code==200, response.text
 assert response.json()["records"][0]["z"]==6

def test_soil_and_water_composition_ingestion_api(tmp_path, monkeypatch):
 monkeypatch.setenv("GGE_INGEST_DIR", str(tmp_path / "ingest"))
 soil={"sample_id":"S-1","collected_at":"2026-12-14T08:00:00Z",
  "latitude":-24.65,"longitude":25.91,"soil_depth":"0-15 cm",
  "results":[{"analyte":"pH","value":6.4,"unit":"pH units"},
             {"analyte":"organic_carbon","value":0.8,"unit":"%"}]}
 water={"sample_id":"W-1","collected_at":"2026-12-14T09:00:00Z",
  "latitude":-24.65,"longitude":25.91,"water_body":"Borehole BH-01",
  "sample_point":"Raw outlet",
  "results":[{"analyte":"calcium","value":32,"unit":"mg/L"},
             {"analyte":"chloride","value":18,"unit":"mg/L"}]}
 soil_response=client.post("/api/v1/science/soil-tests/ingest",json={"records":[soil]})
 water_response=client.post("/api/v1/science/water-composition/ingest",json={"records":[water]})
 assert soil_response.status_code==200, soil_response.text
 assert water_response.status_code==200, water_response.text
 assert soil_response.json()["matrix"]=="soil"
 assert water_response.json()["matrix"]=="water"
 assert soil_response.json()["storage_status"]=="quarantined_original_batch"
 assert water_response.json()["screening"]["accepted"]==1

def test_scientific_knowledge_api_search():
 response=client.get("/api/v1/knowledge/search",params={"q":"Darcy aquifer","domain":"hydrogeology"})
 assert response.status_code==200, response.text
 assert response.json()["items"][0]["name"]=="Darcy's law"


def _offline_manifest_for_api():
 now=datetime.now(timezone.utc)
 stamp=lambda value:value.isoformat().replace("+00:00","Z")
 return {
  "schema_version":"1.0.0","package_id":"bw-gaborone-road-v1",
  "created_at":stamp(now-timedelta(days=1)),
  "expires_at":stamp(now+timedelta(days=14)),
  "max_offline_age_days":30,
  "region":{"name":"Gaborone test region","bbox":[25.7,-24.8,26.1,-24.5]},
  "routing_engine":{"id":"valhalla","version":"3.9.3","profile":"car",
   "graph_built_at":stamp(now-timedelta(days=1)),"graph_sha256":"a"*64},
  "sources":[{"provider_id":"osm","dataset_id":"botswana-extract",
   "dataset_version":"2026-12-15","source_updated_at":stamp(now-timedelta(days=2)),
   "retrieved_at":stamp(now-timedelta(days=1)),"licence_id":"ODbL-1.0",
   "attribution":"© OpenStreetMap contributors","offline_use_allowed":True,
   "redistribution_allowed":False}],
  "assets":[{"path":"tiles/gaborone.pmtiles","media_type":"application/vnd.pmtiles",
   "size_bytes":1024,"sha256":"b"*64},
   {"path":"routing/graph.bin","media_type":"application/octet-stream",
   "size_bytes":2048,"sha256":"c"*64}]
 }


def test_offline_package_manifest_api_is_metadata_only():
 response=client.post("/api/v1/navigation/offline/packages/validate",
                      json={"manifest":_offline_manifest_for_api()})
 assert response.status_code==200, response.text
 result=response.json()
 assert result["freshness"]["status"]=="fresh"
 assert result["rights"]["status"]=="declared_offline_use_permitted_unverified"
 assert result["integrity"]["status"]=="not_verified"
 assert result["offline_route_ready"] is False


def test_offline_package_manifest_api_rejects_unsafe_asset_paths():
 manifest=_offline_manifest_for_api()
 manifest["assets"][0]["path"]="../outside.pmtiles"
 response=client.post("/api/v1/navigation/offline/packages/validate",
                      json={"manifest":manifest})
 assert response.status_code==422


def test_offline_package_manifest_api_rejects_oversized_body():
 oversized=b'{"manifest":{}' + b" "*(512_001) + b"}"
 response=client.post("/api/v1/navigation/offline/packages/validate",
                      content=oversized,headers={"content-type":"application/json"})
 assert response.status_code==413


def test_provider_catalogue_records_current_api_quotas_and_rights():
 providers=json.loads((ROOT/"catalog"/"providers.json").read_text(encoding="utf-8"))["providers"]
 by_id={provider["id"]:provider for provider in providers}
 copernicus=by_id["copernicus_dataspace"]["rate_limits"]
 assert copernicus["general_user_s3"]["requests_per_minute"]==2000
 assert copernicus["general_user_s3"]["rolling_30_day_transfer_tb"]==12
 assert copernicus["sentinel_hub"]["requests_per_minute"]==300
 openaq=by_id["openaq_air_quality"]["rate_limits"]
 assert openaq["free_general_use_per_minute"]==60
 assert openaq["free_general_use_per_hour"]==2000
 gbif=by_id["gbif"]
 assert "no guaranteed fixed request rate" in gbif["rate_limits"]["search_api"]
 assert gbif["data_rights"]["retain_record_level_licence"] is True


def test_sensorthings_v2_is_catalogued_without_assuming_endpoint_access():
 providers=json.loads((ROOT/"catalog"/"providers.json").read_text(encoding="utf-8"))["providers"]
 provider=next(item for item in providers if item["id"]=="ogc_sensorthings_api_v2")
 assert provider["status"]=="standard_candidate_not_connected"
 assert "OData 4.01" in provider["interfaces"]
 assert "No single global quota" in provider["rate_limits"]["policy"]
 assert "endpoint operator" in provider["licence"]
 assert provider["secret_refs"]==[]



def test_user_friendly_workspace_navigation_and_controls_are_served():
    response = client.get("/")
    assert response.status_code == 200
    html = response.text
    for expected in (
        'id="menuToggle"',
        'id="globalSearch"',
        'id="themeToggle"',
        'id="densityToggle"',
        'id="navigationCard"',
        'id="workflowCard"',
        'id="devicesCard"',
        'id="imageCard"',
        'href="#healthCard"',
        'href="#navigationCard"',
        'aria-label="Workspace navigation"',
        'aria-live="polite"',
    ):
        assert expected in html


def test_navigation_exchange_routes_are_mounted_and_operational():
    imported = client.post(
        "/api/v1/navigation/exchange/import",
        json={
            "format": "geojson",
            "content": json.dumps({
                "type": "FeatureCollection",
                "features": [{
                    "type": "Feature",
                    "properties": {"name": "Gaborone test point"},
                    "geometry": {"type": "Point", "coordinates": [25.91, -24.65]},
                }],
            }),
        },
    )
    assert imported.status_code == 200, imported.text
    assert imported.json()["feature_count"] == 1
    assert imported.json()["device_connected"] is False

    exported = client.post(
        "/api/v1/navigation/exchange/export",
        json={
            "format": "geojson",
            "feature_collection": {
                "type": "FeatureCollection",
                "features": [],
            },
        },
    )
    assert exported.status_code == 200, exported.text
    assert exported.json()["format"] == "geojson"


def test_device_controls_are_passive_and_policy_is_available():
    policy = client.get("/api/v1/devices/policy")
    assert policy.status_code == 200, policy.text
    assert isinstance(policy.json(), dict)
    discovery = client.get("/api/v1/devices/discover")
    assert discovery.status_code == 200, discovery.text
    assert isinstance(discovery.json(), dict)


def test_workflow_catalogue_is_available_to_workspace():
    response = client.get("/api/v1/workflow/catalogue")
    assert response.status_code == 200, response.text
    assert isinstance(response.json(), dict)
