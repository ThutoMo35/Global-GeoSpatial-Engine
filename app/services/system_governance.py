"""System blueprint, append-only audit trail and change register."""
from __future__ import annotations
import hashlib, json, os, sqlite3, uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT=Path(__file__).resolve().parents[2]
def _now(): return datetime.now(timezone.utc).isoformat()
def _db():
    path=Path(os.getenv("GGE_GOVERNANCE_DB","var/governance.sqlite3"));path.parent.mkdir(parents=True,exist_ok=True)
    con=sqlite3.connect(path,timeout=15);con.row_factory=sqlite3.Row
    con.execute("""CREATE TABLE IF NOT EXISTS audit_events(
      sequence INTEGER PRIMARY KEY AUTOINCREMENT,event_id TEXT UNIQUE NOT NULL,
      occurred_at TEXT NOT NULL,actor TEXT NOT NULL,event_type TEXT NOT NULL,
      target TEXT NOT NULL,details TEXT NOT NULL,previous_hash TEXT NOT NULL,event_hash TEXT NOT NULL)""")
    con.execute("""CREATE TABLE IF NOT EXISTS change_records(
      change_id TEXT PRIMARY KEY,title TEXT NOT NULL,description TEXT NOT NULL,
      category TEXT NOT NULL,risk TEXT NOT NULL,status TEXT NOT NULL,
      requested_by TEXT NOT NULL,approved_by TEXT,created_at TEXT NOT NULL,
      updated_at TEXT NOT NULL,rollback_plan TEXT NOT NULL,metadata TEXT NOT NULL)""")
    return con

def _audit(con,actor,event_type,target,details):
    previous=con.execute("SELECT event_hash FROM audit_events ORDER BY sequence DESC LIMIT 1").fetchone()
    previous_hash=previous["event_hash"] if previous else "GENESIS"
    occurred=_now();event_id=str(uuid.uuid4())
    canonical=json.dumps({"event_id":event_id,"occurred_at":occurred,"actor":actor,
      "event_type":event_type,"target":target,"details":details,"previous_hash":previous_hash},
      sort_keys=True,separators=(",",":"),ensure_ascii=False)
    digest=hashlib.sha256(canonical.encode()).hexdigest()
    con.execute("""INSERT INTO audit_events(event_id,occurred_at,actor,event_type,target,details,previous_hash,event_hash)
      VALUES(?,?,?,?,?,?,?,?)""",(event_id,occurred,actor,event_type,target,
      json.dumps(details,sort_keys=True,ensure_ascii=False),previous_hash,digest))
    return event_id

def record_event(actor:str,event_type:str,target:str,details:dict[str,Any]|None=None):
    con=_db()
    try:
        event_id=_audit(con,actor[:120],event_type[:80],target[:300],details or {})
        con.commit();return {"event_id":event_id,"status":"recorded"}
    finally: con.close()

def list_events(limit:int=100,event_type:str|None=None):
    con=_db()
    try:
        query="SELECT * FROM audit_events";args=[]
        if event_type: query+=" WHERE event_type=?";args.append(event_type)
        query+=" ORDER BY sequence DESC LIMIT ?";args.append(limit)
        rows=con.execute(query,args).fetchall()
        return {"events":[{**dict(row),"details":json.loads(row["details"])} for row in rows]}
    finally:con.close()

def verify_audit_chain(limit:int=10000):
    con=_db()
    try:
        total=con.execute("SELECT COUNT(*) AS count FROM audit_events").fetchone()["count"]
        rows=con.execute("SELECT * FROM audit_events ORDER BY sequence ASC LIMIT ?",(limit,)).fetchall()
        previous="GENESIS"
        for row in rows:
            if row["previous_hash"]!=previous:return {"valid":False,"checked":len(rows),"failed_sequence":row["sequence"]}
            canonical=json.dumps({"event_id":row["event_id"],"occurred_at":row["occurred_at"],
              "actor":row["actor"],"event_type":row["event_type"],"target":row["target"],
              "details":json.loads(row["details"]),"previous_hash":previous},
              sort_keys=True,separators=(",",":"),ensure_ascii=False)
            digest=hashlib.sha256(canonical.encode()).hexdigest()
            if digest!=row["event_hash"]:return {"valid":False,"checked":len(rows),"failed_sequence":row["sequence"]}
            previous=digest
        return {"valid":True,"checked":len(rows),"total_events":total,"complete":len(rows)==total,"head_hash":previous}
    finally:con.close()

def create_change(title:str,description:str,category:str,risk:str,requested_by:str,rollback_plan:str,metadata:dict|None=None):
    if not all(isinstance(x,str) and x.strip() for x in (title,description,category,risk,requested_by,rollback_plan)):
        raise ValueError("Title, description, category, risk, requester and rollback plan are required.")
    if len(title)>200 or len(description)>5000 or len(rollback_plan)>3000:raise ValueError("Change field exceeds allowed length.")
    if category not in {"code","configuration","data","security","dependency","infrastructure","documentation"}:raise ValueError("Unsupported change category.")
    if risk not in {"low","medium","high","critical"}:raise ValueError("Unsupported risk.")
    change_id="GGE-CHG-"+uuid.uuid4().hex[:12].upper();now=_now();con=_db()
    try:
        payload=json.dumps(metadata or {},sort_keys=True,ensure_ascii=False)
        con.execute("""INSERT INTO change_records VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
          (change_id,title.strip(),description.strip(),category,risk,"proposed",requested_by.strip(),None,now,now,rollback_plan.strip(),payload))
        _audit(con,requested_by,"change.proposed",change_id,{"title":title,"category":category,"risk":risk})
        con.commit()
        return get_change(change_id)
    finally:con.close()

def get_change(change_id:str):
    con=_db()
    try:
        row=con.execute("SELECT * FROM change_records WHERE change_id=?",(change_id,)).fetchone()
        if not row: return None
        item=dict(row);item["metadata"]=json.loads(item["metadata"]);return item
    finally:con.close()

def list_changes(limit:int=100,status:str|None=None):
    con=_db()
    try:
        query="SELECT * FROM change_records";args=[]
        if status:query+=" WHERE status=?";args.append(status)
        query+=" ORDER BY created_at DESC LIMIT ?";args.append(limit)
        items=[]
        for row in con.execute(query,args):
            item=dict(row);item["metadata"]=json.loads(item["metadata"]);items.append(item)
        return {"changes":items}
    finally:con.close()

def transition_change(change_id:str,status:str,actor:str,approved_by:str|None=None):
    allowed={"proposed":{"approved","rejected","cancelled"},"approved":{"in_progress","cancelled"},
      "in_progress":{"implemented","failed","rolled_back"},"failed":{"proposed","cancelled"},
      "implemented":{"rolled_back"},"rejected":set(),"cancelled":set(),"rolled_back":set()}
    if status not in {"approved","rejected","cancelled","in_progress","implemented","failed","rolled_back","proposed"}:
        raise ValueError("Unsupported change status.")
    con=_db()
    try:
        row=con.execute("SELECT * FROM change_records WHERE change_id=?",(change_id,)).fetchone()
        if not row: return None
        if status not in allowed[row["status"]]:raise ValueError(f"Invalid transition: {row['status']} -> {status}")
        if status=="approved" and (not approved_by or not approved_by.strip()):
            raise ValueError("An approver identity is required.")
        if status=="approved" and approved_by.strip().casefold()==row["requested_by"].strip().casefold():
            raise ValueError("The approver must be different from the requester.")
        con.execute("UPDATE change_records SET status=?,approved_by=COALESCE(?,approved_by),updated_at=? WHERE change_id=?",
          (status,approved_by,_now(),change_id))
        _audit(con,actor,"change."+status,change_id,{"from":row["status"],"to":status,"approved_by":approved_by})
        con.commit()
        return get_change(change_id)
    finally:con.close()

def system_blueprint(app):
    routes=[]
    for route in app.routes:
        path=getattr(route,"path",None)
        if path and path not in {"/openapi.json","/docs","/redoc"}:
            routes.append({"path":path,"methods":sorted(getattr(route,"methods",[]) or []),"name":getattr(route,"name","")})
    routes.sort(key=lambda x:(x["path"],x["methods"]))
    return {"system":"Global GeoSpatial Engine","version":app.version,
      "architecture":{"style":"modular FastAPI service with shared core services and API routers",
        "layers":[
          {"name":"Experience","components":["frontend/index.html","interactive data workspace"]},
          {"name":"API gateway","components":["FastAPI routers","security headers","request validation","exception handlers"]},
          {"name":"Core services","components":["configuration","runtime stabilizer","system operations","scientific core","workflow orchestration"]},
          {"name":"Domain services","components":["environmental intelligence","geospatial analysis","ecology","research discovery","data connectors","data workspace"]},
          {"name":"Persistence","components":["SQLite workflow store","SQLite observation ledger","SQLite governance audit and change register","catalog JSON"]},
          {"name":"External sources","components":["allowlisted provider adapters","licensed data and scholarly APIs"]}],
        "principles":["one canonical service per responsibility","provenance-preserving ingestion","least privilege","human approval for risky changes","auditable operations","no duplicate parallel registries"]},
      "routes":routes,"generated_at":_now(),"note":"Runtime route inventory is generated from the running FastAPI application; component inventory is the maintained architecture blueprint."}
