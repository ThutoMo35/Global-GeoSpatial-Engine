"""Deterministic scientific workflow primitives for sensor and field observations."""
from __future__ import annotations
from datetime import datetime, timezone
from math import isfinite, sqrt
from typing import Any

PROCESS_CATALOGUE = [
 {"id":"intake","name":"Data intake and provenance","operations":["format detection","source/device identity","timestamp and coordinate validation","immutable source hash"]},
 {"id":"qa_qc","name":"Quality assurance and quality control","operations":["schema checks","range and missingness flags","duplicate detection","sensor status and calibration flags","outlier flags without deletion"]},
 {"id":"harmonise","name":"Harmonisation","operations":["unit normalisation with explicit conversion rules","UTC timestamp normalisation","coordinate reference system validation","controlled vocabularies"]},
 {"id":"derive","name":"Scientific derivation","operations":["documented formula registry","parameter and unit checks","uncertainty propagation where supported","versioned algorithm identifiers"]},
 {"id":"analyse","name":"Analysis","operations":["descriptive statistics","temporal aggregation","spatial grouping","trend and anomaly screening"]},
 {"id":"validate","name":"Independent validation","operations":["holdout or reference comparison","residual diagnostics","sensitivity analysis","uncertainty and limitations"]},
 {"id":"publish","name":"Reproducible output","operations":["source lineage","algorithm and configuration versions","quality flags","export manifest"]}
]

def scientific_process_catalogue():
 return {"processes":PROCESS_CATALOGUE,"execution_status":"catalogue_and_observation_screening_available",
 "not_yet_implemented":["general-purpose workflow scheduler","automated unit ontology resolver","calibrated sensor correction engine","validated hydrological/geodynamic numerical solvers"],
 "principles":["preserve raw observations","never silently impute or delete","retain units and coordinate reference systems","record algorithms and versions","separate measured, derived and inferred values"]}

def screen_observations(records:list[dict[str,Any]])->dict:
 if not isinstance(records,list) or not records or len(records)>10000:
  raise ValueError("records must contain between 1 and 10000 observations")
 required={"observed_at","variable","value","unit","device_id","latitude","longitude"}
 results=[]; seen=set(); accepted=0
 for index,row in enumerate(records):
  if not isinstance(row,dict):
   results.append({"index":index,"status":"quarantined","reasons":["record_not_object"]}); continue
  reasons=[]
  missing=sorted(required-set(row))
  if missing: reasons.append("missing:"+",".join(missing))
  if not missing:
   try:
    stamp=datetime.fromisoformat(str(row["observed_at"]).replace("Z","+00:00"))
    if stamp.tzinfo is None: reasons.append("timestamp_timezone_missing")
   except (ValueError,TypeError): reasons.append("invalid_timestamp")
   value=row["value"]
   if isinstance(value,bool) or not isinstance(value,(int,float)) or not isfinite(float(value)): reasons.append("value_not_finite_numeric")
   if not isinstance(row["unit"],str) or not row["unit"].strip(): reasons.append("unit_missing")
   if not isinstance(row["variable"],str) or not row["variable"].strip(): reasons.append("variable_missing")
   if not isinstance(row["device_id"],str) or not row["device_id"].strip(): reasons.append("device_id_missing")
   for key,low,high in (("latitude",-90,90),("longitude",-180,180)):
    coord=row[key]
    if isinstance(coord,bool) or not isinstance(coord,(int,float)) or not isfinite(float(coord)) or not low<=float(coord)<=high:
     reasons.append("invalid_"+key)
  fingerprint=repr(sorted((k,repr(v)) for k,v in row.items()))
  duplicate=fingerprint in seen; seen.add(fingerprint)
  if duplicate: reasons.append("duplicate_record")
  if reasons: results.append({"index":index,"status":"quarantined","reasons":reasons})
  else: accepted+=1; results.append({"index":index,"status":"accepted","reasons":[]})
 return {"total":len(records),"accepted":accepted,"quarantined":len(records)-accepted,
  "records":results,"observations_modified":False,
  "notice":"Screening only. No calibration, unit conversion, scientific validity or sensor accuracy is inferred."}

def descriptive_summary(records:list[dict[str,Any]])->dict:
 screened=screen_observations(records)
 if screened["quarantined"]: raise ValueError("All records must pass intake screening before summary.")
 groups={}
 for row in records:
  key=(row["variable"],row["unit"]); groups.setdefault(key,[]).append(float(row["value"]))
 summary=[]
 for (variable,unit),values in sorted(groups.items()):
  mean=sum(values)/len(values)
  summary.append({"variable":variable,"unit":unit,"n":len(values),"mean":mean,
   "min":min(values),"max":max(values),"sample_stddev":sqrt(sum((v-mean)**2 for v in values)/(len(values)-1)) if len(values)>1 else None,
   "standard_error":sqrt(sum((v-mean)**2 for v in values)/(len(values)-1))/sqrt(len(values)) if len(values)>1 else None})
 return {"groups":summary,"method":"descriptive_statistics_v1","warning":"Standard error describes sampling variability under assumptions; it is not total measurement uncertainty."}
