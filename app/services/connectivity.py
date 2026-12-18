"""Safe interoperability registry and connector contract for extending external systems."""
from __future__ import annotations
from datetime import datetime, timezone
from typing import Any
import re

PROTOCOLS = {
 "rest_openapi":{"purpose":"HTTP APIs described by OpenAPI","operations":["discover","read"],"write_default":False},
 "ogc_api_features":{"purpose":"Interoperable geospatial feature access","operations":["conformance","collections","items"],"write_default":False},
 "ogc_api_edr":{"purpose":"Environmental data retrieval by spatial/temporal query","operations":["conformance","query"],"write_default":False},
 "ogc_api_processes":{"purpose":"Discover and invoke geospatial processing workflows","operations":["conformance","processes","execute"],"write_default":False},
 "stac":{"purpose":"Discover spatiotemporal Earth observation assets","operations":["landing","collections","search"],"write_default":False},
 "wms_wmts":{"purpose":"Map image and tile services","operations":["capabilities","map","tile"],"write_default":False},
 "wfs_ogc_api_features":{"purpose":"Vector feature services","operations":["capabilities","query"],"write_default":False},
 "sensorthings":{"purpose":"Sensor, Things, Datastream and Observations","operations":["service_root","things","observations"],"write_default":False},
 "mcp":{"purpose":"Discover and invoke explicitly approved MCP tools","operations":["initialize","list_tools","call_tool"],"write_default":False},
 "webhook":{"purpose":"Event notifications from approved systems","operations":["receive"],"write_default":False},
 "database":{"purpose":"Read-only database views and controlled ETL","operations":["inspect_schema","read"],"write_default":False},
 "file_exchange":{"purpose":"GeoPackage, GeoJSON, CSV, GeoTIFF, NetCDF, Parquet and cloud-optimised rasters","operations":["validate","ingest"],"write_default":False}
}

CONNECTORS = [
 {"id":"qgis","name":"QGIS","protocols":["ogc_api_features","wms_wmts","wfs_ogc_api_features","file_exchange"],"direction":["inbound","outbound"],"status":"contract_available_not_connected","purpose":"Exchange vector/raster layers, styles and project data."},
 {"id":"geoserver","name":"GeoServer","protocols":["ogc_api_features","wms_wmts","wfs_ogc_api_features"],"direction":["inbound","outbound"],"status":"contract_available_not_connected","purpose":"Publish and consume interoperable geospatial services."},
 {"id":"arcgis","name":"ArcGIS Enterprise / Online","protocols":["rest_openapi","ogc_api_features","wms_wmts","file_exchange"],"direction":["inbound","outbound"],"status":"contract_available_not_connected","purpose":"Connect feature services, map services and approved exports."},
 {"id":"postgis","name":"PostgreSQL / PostGIS","protocols":["database"],"direction":["inbound","outbound"],"status":"contract_available_not_connected","purpose":"Spatial data warehouse integration through scoped database roles."},
 {"id":"duckdb","name":"DuckDB","protocols":["database","file_exchange"],"direction":["inbound","outbound"],"status":"contract_available_not_connected","purpose":"Local analytical exchange and reproducible data transformations."},
 {"id":"stac_catalogues","name":"STAC catalogues","protocols":["stac"],"direction":["inbound"],"status":"protocol_supported_provider_specific_connection_required","purpose":"Discover satellite, drone, lidar, DEM and other spatiotemporal assets."},
 {"id":"sensor_platforms","name":"SensorThings / IoT platforms","protocols":["sensorthings","webhook"],"direction":["inbound"],"status":"contract_available_not_connected","purpose":"Consume environmental sensors and monitoring observations."},
 {"id":"mcp_servers","name":"External MCP servers","protocols":["mcp"],"direction":["inbound","outbound"],"status":"contract_available_not_connected","purpose":"Discover external tools and expose approved GGE capabilities to other agents."},
 {"id":"workflow_engines","name":"n8n / workflow engines","protocols":["webhook","rest_openapi"],"direction":["inbound","outbound"],"status":"contract_available_not_connected","purpose":"Orchestrate approved event-driven workflows and notifications."},
 {"id":"environmental_lims","name":"Environmental laboratory / LIMS","protocols":["rest_openapi","database","file_exchange"],"direction":["inbound","outbound"],"status":"contract_available_not_connected","purpose":"Exchange chain-of-custody, sample, analytical result and QA/QC records."},
 {"id":"erp_crm","name":"ERP / CRM / asset management","protocols":["rest_openapi","database","webhook"],"direction":["inbound","outbound"],"status":"contract_available_not_connected","purpose":"Integrate work orders, budgets, assets, projects and stakeholder records."},
 {"id":"field_apps","name":"Mobile field data collection","protocols":["rest_openapi","file_exchange","webhook"],"direction":["inbound","outbound"],"status":"contract_available_not_connected","purpose":"Synchronise offline surveys, GPS tracks, forms, photos and monitoring visits."}
]

def connector_catalogue()->dict:
 return {"protocols":PROTOCOLS,"connectors":CONNECTORS,
         "connector_contract":{"required":["id","name","protocol","base_url_or_local_binding","auth_ref","capabilities","data_mapping","licence","health_check","rate_limit","timeout_seconds","retry_policy","provenance_policy"],
          "optional":["webhook_events","schema_version","transformations","quality_rules"],
          "security":["HTTPS required for remote endpoints","allowlisted hosts only","private-network and loopback targets blocked for remote URLs","no credentials in URLs or logs","read-only by default","writes require per-action approval","least-privilege credentials","bounded timeouts and payloads","audit every external call","validate incoming payloads and quarantine files"]},
         "retrieved_at":datetime.now(timezone.utc).isoformat(),
         "status_note":"These are connector contracts and candidate integrations; no external customer system is connected until configured and tested."}

def validate_connector_manifest(item:dict[str,Any])->dict:
 required=("id","name","protocol","base_url","capabilities","auth_ref","licence")
 missing=[key for key in required if key not in item]
 if missing: raise ValueError("Missing required connector fields: "+", ".join(missing))
 if item["protocol"] not in PROTOCOLS: raise ValueError("Unsupported protocol.")
 if not re.fullmatch(r"[a-z][a-z0-9_-]{1,63}",str(item["id"])): raise ValueError("Invalid connector id.")
 url=str(item["base_url"])
 if not (url.startswith("https://") or url.startswith("local://")): raise ValueError("Remote connectors must use HTTPS; local bindings must use local://.")
 if "@" in url or any(x in url.lower() for x in ("localhost","127.0.0.1","0.0.0.0","169.254.","metadata.google")) and url.startswith("https://"):
  raise ValueError("Credentials and local/metadata network targets are not allowed in connector URLs.")
 if not isinstance(item["capabilities"],list) or not item["capabilities"]: raise ValueError("capabilities must be a non-empty list.")
 if any(not isinstance(x,str) or len(x)>80 for x in item["capabilities"]): raise ValueError("Invalid capability name.")
 if len(url)>2048: raise ValueError("base_url is too long.")
 return {"valid":True,"connector_id":item["id"],"protocol":item["protocol"],
         "write_enabled":False,"requires_operator_approval":True,
         "note":"Manifest validation only; it does not connect, authenticate or execute remote actions."}
