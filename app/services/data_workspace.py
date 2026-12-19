"""Canonical append-only tabular ingestion ledger with idempotent deduplication."""
from __future__ import annotations
import hashlib, json, os, sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

def _connect():
    path=Path(os.getenv("GGE_DATA_LEDGER_DB","var/data_ledger.sqlite3"))
    path.parent.mkdir(parents=True,exist_ok=True)
    con=sqlite3.connect(path,timeout=20)
    con.row_factory=sqlite3.Row
    con.execute("""CREATE TABLE IF NOT EXISTS observations(
      id INTEGER PRIMARY KEY, dataset TEXT NOT NULL, source TEXT NOT NULL,
      record_key TEXT NOT NULL, observed_at TEXT NOT NULL, ingested_at TEXT NOT NULL,
      payload TEXT NOT NULL, content_hash TEXT NOT NULL,
      UNIQUE(dataset,source,record_key,observed_at,content_hash))""")
    con.execute("CREATE INDEX IF NOT EXISTS idx_observations_time ON observations(dataset,observed_at)")
    return con

def _timestamp(value: str | None) -> str:
    raw=value or datetime.now(timezone.utc).isoformat()
    try: parsed=datetime.fromisoformat(raw.replace("Z","+00:00"))
    except (TypeError,ValueError) as exc: raise ValueError("observed_at must be ISO-8601") from exc
    if parsed.tzinfo is None: raise ValueError("observed_at must include a timezone")
    return parsed.astimezone(timezone.utc).isoformat()

def ingest_records(dataset: str, source: str, records: list[dict[str,Any]], observed_at: str | None=None):
    if not dataset or len(dataset)>120 or not dataset.replace("_","").replace("-","").isalnum():
        raise ValueError("Invalid dataset identifier")
    if not source or len(source)>500: raise ValueError("A source identifier is required")
    if not isinstance(records,list) or not 1<=len(records)<=10000 or any(not isinstance(x,dict) for x in records):
        raise ValueError("Provide 1..10000 object records")
    default_time=_timestamp(observed_at); inserted=duplicates=0; now=datetime.now(timezone.utc).isoformat()
    con=_connect()
    try:
        for record in records:
            stamp=_timestamp(record.get("observed_at") or record.get("timestamp") or default_time)
            payload=json.dumps(record,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False)
            digest=hashlib.sha256(payload.encode()).hexdigest()
            key=str(record.get("id") or record.get("record_id") or record.get("station_id") or digest)
            cur=con.execute("""INSERT OR IGNORE INTO observations
              (dataset,source,record_key,observed_at,ingested_at,payload,content_hash)
              VALUES(?,?,?,?,?,?,?)""",(dataset,source,key,stamp,now,payload,digest))
            if cur.rowcount: inserted+=1
            else: duplicates+=1
        con.commit()
    finally: con.close()
    return {"dataset":dataset,"source":source,"received":len(records),"inserted":inserted,
      "duplicates":duplicates,"storage":"append_only_sqlite","deduplication":"exact payload hash within dataset/source/key/time",
      "notice":"Records from different sources and conflicting revisions are retained, not silently merged."}

def _numeric_values(value: Any):
    if isinstance(value, bool):
        return []
    if isinstance(value, (int, float)):
        return [float(value)]
    if isinstance(value, dict):
        values=[]
        for nested in value.values():
            values.extend(_numeric_values(nested))
        return values
    if isinstance(value, list):
        values=[]
        for nested in value:
            values.extend(_numeric_values(nested))
        return values
    return []

def _flatten_numeric(record: dict[str, Any], prefix: str=""):
    output={}
    for key,value in record.items():
        name=f"{prefix}.{key}" if prefix else str(key)
        if isinstance(value, dict):
            output.update(_flatten_numeric(value,name))
        elif isinstance(value,list):
            numbers=_numeric_values(value)
            if numbers:
                output[name]=numbers
        elif isinstance(value,(int,float)) and not isinstance(value,bool):
            output[name]=[float(value)]
    return output

def compare_periods(dataset: str, current_start: str, current_end: str, historical_start: str, historical_end: str, limit: int=10000):
    if not 1<=limit<=10000: raise ValueError("limit must be 1..10000")
    periods=[(_timestamp(x),_timestamp(y)) for x,y in ((current_start,current_end),(historical_start,historical_end))]
    if any(a>b for a,b in periods): raise ValueError("Period start must not exceed end")
    con=_connect()
    try:
        results=[]
        for start,end in periods:
            rows=con.execute("SELECT payload FROM observations WHERE dataset=? AND observed_at>=? AND observed_at<=? ORDER BY observed_at LIMIT ?",(dataset,start,end,limit)).fetchall()
            records=[json.loads(row["payload"]) for row in rows]
            numeric={}
            flattened=[_flatten_numeric(row) for row in records]
            columns=sorted({key for row in flattened for key in row})
            for column in columns:
                values=[value for row in flattened for value in row.get(column,[])]
                if values:
                    numeric[column]={"count":len(values),"mean":sum(values)/len(values),"min":min(values),"max":max(values)}
            results.append({"start":start,"end":end,"records":len(records),"numeric":numeric})
    finally: con.close()
    before,after=results[1],results[0]; changes={}
    for column in sorted(set(before["numeric"])|set(after["numeric"])):
        old=before["numeric"].get(column,{}).get("mean"); new=after["numeric"].get(column,{}).get("mean")
        changes[column]={"historical_mean":old,"current_mean":new,
          "absolute_change":new-old if old is not None and new is not None else None,
          "percent_change":((new-old)/abs(old)*100) if old not in (None,0) and new is not None else None}
    return {"dataset":dataset,"current":after,"historical":before,"mean_comparison":changes,
      "notice":"Descriptive period comparison only; periods, units, sampling, seasonality and comparability require scientific review."}

def list_records(dataset: str, limit: int = 10000):
    """Read stored observations from the canonical workspace ledger."""
    if not dataset or len(dataset)>120:
        raise ValueError("Invalid dataset identifier")
    if not 1 <= limit <= 10000:
        raise ValueError("limit must be 1..10000")
    con=_connect()
    try:
        rows=con.execute(
            "SELECT source,observed_at,ingested_at,payload FROM observations WHERE dataset=? ORDER BY observed_at DESC LIMIT ?",
            (dataset,limit),
        ).fetchall()
        return [
            {"source":row["source"],"observed_at":row["observed_at"],
             "ingested_at":row["ingested_at"],"record":json.loads(row["payload"])}
            for row in rows
        ]
    finally:
        con.close()
