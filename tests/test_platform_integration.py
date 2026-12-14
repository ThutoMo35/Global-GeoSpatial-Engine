"""Cross-module smoke tests for application wiring and static catalogues."""
import json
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
  "/api/v1/maps/layers/{layer}/features","/api/v1/ecology/processes","/api/v1/ecology/diversity","/api/v1/ecology/feasibility","/api/v1/data/transform","/api/v1/science/soil-tests/catalogue","/api/v1/science/water-composition/catalogue","/api/v1/knowledge/catalogue","/api/v1/knowledge/search"}
 assert {"/health","/api/v1/info","/api/v1/connectivity/catalogue","/api/v1/knowledge/catalogue"} <= paths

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
