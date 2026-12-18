"""Allowlisted live provider adapters with rights preflight and provenance."""
from datetime import datetime,timezone
import hashlib,json,httpx
CONNECTORS={
 "open-meteo-forecast":{"domain":"atmosphere","url":"https://api.open-meteo.com/v1/forecast","licence":"CC-BY-4.0","commercial":"noncommercial_only","attribution":"Open-Meteo and underlying model providers; cite and disclose modifications","fields":["latitude","longitude","current","hourly","daily","timezone"]},
 "open-meteo-marine":{"domain":"marine","url":"https://marine-api.open-meteo.com/v1/marine","licence":"CC-BY-4.0","commercial":"noncommercial_only","attribution":"Open-Meteo and underlying model providers; cite and disclose modifications","fields":["latitude","longitude","hourly","daily","timezone"]},
 "gbif-occurrences":{"domain":"land","url":"https://api.gbif.org/v1/occurrence/search","licence":"record_level","commercial":"record_level_review","attribution":"Preserve each record licence, dataset attribution and DOI","fields":["scientificName","country","decimalLatitude","decimalLongitude","limit","offset"]},
 "nasa-cmr-search":{"domain":"land","url":"https://cmr.earthdata.nasa.gov/search/granules.json","licence":"collection_specific","commercial":"collection_review","attribution":"Preserve collection DOI, provider and citation","fields":["short_name","bounding_box","temporal","page_size"]}}
def connector_catalogue():return {"connectors":[dict(id=k,**v,status="live_http_adapter") for k,v in CONNECTORS.items()],"notice":"Only fixed endpoints are called. Product-level licences must be retained and checked."}
def fetch_provider_data(connector_id,parameters,purpose="research_noncommercial",declared_licence=None,timeout=20):
 if connector_id not in CONNECTORS:raise ValueError("Connector not allowlisted")
 s=CONNECTORS[connector_id]
 if purpose not in {"research_noncommercial","commercial","internal"}:raise ValueError("Invalid use purpose")
 if s["commercial"]=="noncommercial_only" and purpose=="commercial":raise PermissionError("Commercial use requires provider commercial plan or permission")
 if s["commercial"] in {"record_level_review","collection_review"} and purpose=="commercial":
  if declared_licence not in {"CC0-1.0","CC-BY-4.0","CC-BY-3.0","public-domain"}:raise PermissionError("Commercial use requires a verified commercial-compatible licence; unknown or non-commercial terms are blocked")
 if not isinstance(parameters,dict) or set(parameters)-set(s["fields"]):raise ValueError("Unsupported connector parameters")
 if connector_id.startswith("open-meteo"):
  for k,lo,hi in [("latitude",-90,90),("longitude",-180,180)]:
   v=parameters.get(k)
   if isinstance(v,bool) or not isinstance(v,(int,float)) or not lo<=v<=hi:raise ValueError("Valid "+k+" required")
 with httpx.Client(timeout=timeout,follow_redirects=False,headers={"User-Agent":"Global-GeoSpatial-Engine/0.7"}) as c:
  r=c.get(s["url"],params=parameters);r.raise_for_status();payload=r.json()
 raw=json.dumps(payload,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
 return {"connector":connector_id,"domain":s["domain"],"data":payload,"provenance":{"provider_url":s["url"],"retrieved_at":datetime.now(timezone.utc).isoformat(),"sha256":hashlib.sha256(raw).hexdigest(),"licence":declared_licence or s["licence"],"rights_gate":"passed_for_requested_purpose","purpose":purpose,"attribution_required":s["attribution"],"parameters":parameters}}
