"""Cross-module smoke tests for application wiring and static catalogues."""
import json
from pathlib import Path
from fastapi.testclient import TestClient
from app.main import app

client=TestClient(app)
ROOT=Path(__file__).resolve().parents[1]

def test_all_core_routers_are_mounted():
 paths={route.path for route in app.routes}
 expected={"/health","/api/v1/info","/api/v1/connectivity/catalogue",
  "/api/v1/cbnrm/catalogue","/api/v1/earth-intelligence/catalogue",
  "/api/v1/environmental-health/providers","/api/v1/fluid-dynamics/formulae","/api/v1/geoscience/formulae",
  "/api/v1/geoscience/hypotheses","/api/v1/reengineering/cycle",
  "/api/v1/science/processes","/api/v1/devices/discover",
  "/api/v1/maps/layers/{layer}/features","/api/v1/ecology/processes","/api/v1/ecology/diversity","/api/v1/ecology/feasibility","/api/v1/data/transform"}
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
