import pytest
from app.services.connectivity import connector_catalogue,validate_connector_manifest
from app.services.cbnrm import cbnrm_catalogue,validate_cb_nrm_project

def test_connector_protocols_and_systems_catalogued():
 result=connector_catalogue()
 assert {"mcp","stac","ogc_api_features","sensorthings"} <= set(result["protocols"])
 assert {"qgis","arcgis","geoserver","postgis","field_apps"} <= {x["id"] for x in result["connectors"]}

def test_connector_manifest_is_read_only_and_rejects_insecure_urls():
 valid={"id":"my-system","name":"My System","protocol":"rest_openapi","base_url":"https://example.org/api","capabilities":["read"],"auth_ref":"MY_API_TOKEN","licence":"provider terms"}
 assert validate_connector_manifest(valid)["write_enabled"] is False
 with pytest.raises(ValueError): validate_connector_manifest({**valid,"base_url":"http://example.org"})
 with pytest.raises(ValueError): validate_connector_manifest({**valid,"base_url":"https://127.0.0.1/admin"})

def test_botswana_cb_nrm_local_profile():
 p=cbnrm_catalogue()["profile"]
 assert p["country_code"]=="BWA"
 assert p["primary_law"]["act_number"]=="Act 18 of 2025"
 assert "veld products and veld resources" in p["natural_resource_themes"]

def test_cb_nrm_screen_requires_consultation_evidence():
 project={"project_name":"Community conservancy","community_id":"c1","district":"North-West","resource_themes":["wildlife and habitat"],"management_plan_period":"2026-2030","consultation_evidence":["minutes-001"]}
 assert validate_cb_nrm_project(project)["valid_for_initial_screening"] is True
 with pytest.raises(ValueError): validate_cb_nrm_project({**project,"consultation_evidence":[]})
