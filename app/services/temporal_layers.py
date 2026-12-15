"""Append-only, time-aware GeoJSON feature store for historical and current map layers."""
from __future__ import annotations
import json, os, sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from shapely.geometry import shape, mapping

def _db():
    path=Path(os.getenv("GGE_SPATIAL_HISTORY_DB","var/spatial_history.sqlite3"))
    path.parent.mkdir(parents=True,exist_ok=True)
    con=sqlite3.connect(path,timeout=15)
    con.row_factory=sqlite3.Row
    con.execute("""CREATE TABLE IF NOT EXISTS features (
      id INTEGER PRIMARY KEY AUTOINCREMENT, layer TEXT NOT NULL, feature_id TEXT NOT NULL,
      observed_at TEXT NOT NULL, ingested_at TEXT NOT NULL, source TEXT NOT NULL,
      geometry_json TEXT NOT NULL, properties_json TEXT NOT NULL, source_hash TEXT NOT NULL,
      UNIQUE(layer,feature_id,observed_at,source_hash))""")
    con.execute("CREATE INDEX IF NOT EXISTS idx_features_layer_time ON features(layer,observed_at)")
    return con

def _time(value):
    try: dt=datetime.fromisoformat(str(value).replace("Z","+00:00"))
    except (ValueError,TypeError) as exc: raise ValueError("observed_at must be an ISO-8601 timestamp") from exc
    if dt.tzinfo is None: raise ValueError("observed_at must include a timezone")
    return dt.astimezone(timezone.utc).isoformat()

def ingest_features(layer:str,features:list[dict[str,Any]],source:str,allow_backfill:bool=True):
    if not layer or len(layer)>100 or not layer.replace("_","").replace("-","").isalnum():
        raise ValueError("Invalid layer identifier")
    if not isinstance(source,str) or not source.strip() or len(source)>300:
        raise ValueError("A source identifier is required")
    if not features or len(features)>5000: raise ValueError("Provide 1 to 5000 GeoJSON features")
    inserted=duplicates=0; errors=[]
    con=_db()
    try:
        for i,f in enumerate(features):
            try:
                if not isinstance(f,dict) or f.get("type")!="Feature": raise ValueError("Expected GeoJSON Feature")
                geom=shape(f.get("geometry") or {})
                if geom.is_empty or not geom.is_valid: raise ValueError("Geometry is empty or invalid")
                props=f.get("properties") or {}
                if not isinstance(props,dict): raise ValueError("properties must be an object")
                observed=_time(props.get("observed_at") or props.get("valid_time"))
                fid=str(f.get("id") or props.get("feature_id") or "")
                if not fid: raise ValueError("Feature id or properties.feature_id is required")
                canonical=json.dumps({"geometry":mapping(geom),"properties":props},sort_keys=True,separators=(",",":"),allow_nan=False)
                import hashlib
                digest=hashlib.sha256(canonical.encode()).hexdigest()
                cur=con.execute("INSERT OR IGNORE INTO features(layer,feature_id,observed_at,ingested_at,source,geometry_json,properties_json,source_hash) VALUES(?,?,?,?,?,?,?,?)",
                  (layer,fid,observed,datetime.now(timezone.utc).isoformat(),source,json.dumps(mapping(geom)),json.dumps(props),digest))
                if cur.rowcount: inserted+=1
                else: duplicates+=1
            except (ValueError,TypeError,KeyError) as exc: errors.append({"index":i,"error":str(exc)})
        con.commit()
    finally: con.close()
    return {"layer":layer,"received":len(features),"inserted":inserted,"duplicates":duplicates,
      "rejected":len(errors),"errors":errors,"historical_backfill_enabled":allow_backfill,
      "storage":"append_only_sqlite","notice":"Historical observations are retained; new observations do not overwrite prior feature versions."}

def query_features(layer:str,start:str|None=None,end:str|None=None,at:str|None=None,limit:int=5000):
    if not 1<=limit<=10000: raise ValueError("limit must be 1..10000")
    params=[layer]; clause="layer=?"
    if at:
        stamp=_time(at); clause+=" AND observed_at<=?"; params.append(stamp)
        # latest version per feature as of the requested instant
        sql=f"""SELECT f.* FROM features f JOIN (SELECT feature_id,MAX(observed_at) t FROM features WHERE {clause} GROUP BY feature_id) x ON f.feature_id=x.feature_id AND f.observed_at=x.t WHERE f.layer=? ORDER BY f.feature_id LIMIT ?"""
        params2=params+[layer,limit]
    else:
        if start: clause+=" AND observed_at>=?"; params.append(_time(start))
        if end: clause+=" AND observed_at<=?"; params.append(_time(end))
        sql=f"SELECT * FROM features WHERE {clause} ORDER BY observed_at,feature_id LIMIT ?"
        params2=params+[limit]
    con=_db()
    try: rows=con.execute(sql,params2).fetchall()
    finally: con.close()
    return {"type":"FeatureCollection","features":[{"type":"Feature","id":r["feature_id"],"geometry":json.loads(r["geometry_json"]),
      "properties":{**json.loads(r["properties_json"]),"observed_at":r["observed_at"],"source":r["source"],"ingested_at":r["ingested_at"]}} for r in rows],
      "layer":layer,"count":len(rows),"temporal_mode":"snapshot" if at else "interval","as_of":_time(at) if at else None}
