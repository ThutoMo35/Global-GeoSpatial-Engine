"""Persistent, evidence-gated GGE project workflow state machine.

This coordinates existing services; it does not itself fetch data or certify results.
"""
from __future__ import annotations

import json
import os
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

STAGES = [
    {"id": "intake", "name": "Project intake", "purpose": "Define question, area, time period, scope, constraints and intended decision."},
    {"id": "acquire_data", "name": "Data acquisition", "purpose": "Identify licensed sources, retrieve/import data and retain original source records."},
    {"id": "qa_qc", "name": "Provenance and QA/QC", "purpose": "Validate source, timestamps, units, CRS, coordinates, completeness, duplicates and uncertainty."},
    {"id": "harmonize", "name": "Harmonisation", "purpose": "Align schemas, units, coordinate reference systems and temporal resolution with traceable transformations."},
    {"id": "analyze", "name": "Spatial and scientific analysis", "purpose": "Run selected deterministic GIS, statistical, ecological, hydrological or engineering analyses."},
    {"id": "independent_validate", "name": "Independent validation", "purpose": "Cross-check methods, assumptions, calculations, source evidence and uncertainty."},
    {"id": "human_review", "name": "Human review and approval", "purpose": "A qualified responsible reviewer assesses evidence, limitations and intended use."},
    {"id": "publish", "name": "Report and publish", "purpose": "Generate versioned outputs with methods, provenance, uncertainty and review status."},
    {"id": "archive", "name": "Archive and close", "purpose": "Retain reproducible inputs, outputs, audit events and retention/deletion metadata."},
]
STAGE_IDS = [stage["id"] for stage in STAGES]


def _db_path(db_path: str | None = None) -> str:
    path = db_path or os.getenv("GGE_WORKFLOW_DB", "var/workflows.sqlite3")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    return path


def _connect(db_path: str | None = None) -> sqlite3.Connection:
    conn = sqlite3.connect(_db_path(db_path), timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("""CREATE TABLE IF NOT EXISTS workflow_runs (
        run_id TEXT PRIMARY KEY, project TEXT NOT NULL, objective TEXT NOT NULL,
        status TEXT NOT NULL, stage_index INTEGER NOT NULL, created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL, events TEXT NOT NULL
    )""")
    return conn


def workflow_catalogue() -> dict[str, Any]:
    return {
        "name": "GGE end-to-end scientific project workflow",
        "version": "1.0",
        "stages": STAGES,
        "controls": [
            "Original inputs are retained; transformations must be traceable.",
            "Evidence is required to complete every stage.",
            "Independent validation is a distinct stage from analysis.",
            "Human approval is mandatory before report publication.",
            "No automatic legal, environmental, engineering or statutory certification.",
            "External writes, device control and production changes are out of scope.",
        ],
        "status": "executable_persistent_workflow_state_machine",
    }


def create_workflow(project: str, objective: str, db_path: str | None = None) -> dict[str, Any]:
    project, objective = project.strip(), objective.strip()
    if not project or not objective:
        raise ValueError("project and objective are required")
    if len(project) > 200 or len(objective) > 2000:
        raise ValueError("project or objective exceeds the allowed length")
    now = datetime.now(timezone.utc).isoformat()
    run_id = str(uuid.uuid4())
    events = [{"event": "created", "stage": "intake", "at": now}]
    with _connect(db_path) as conn:
        conn.execute(
            "INSERT INTO workflow_runs VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (run_id, project, objective, "active", 0, now, now,
             json.dumps(events, separators=(",", ":"))),
        )
    return get_workflow(run_id, db_path)


def get_workflow(run_id: str, db_path: str | None = None) -> dict[str, Any]:
    with _connect(db_path) as conn:
        row = conn.execute("SELECT * FROM workflow_runs WHERE run_id=?", (run_id,)).fetchone()
    if row is None:
        raise KeyError("workflow run not found")
    events = json.loads(row["events"])
    index = row["stage_index"]
    return {
        "run_id": row["run_id"], "project": row["project"], "objective": row["objective"],
        "status": row["status"], "current_stage": STAGE_IDS[index] if index < len(STAGES) else None,
        "completed_stages": STAGE_IDS[:index], "stages": STAGES,
        "created_at": row["created_at"], "updated_at": row["updated_at"], "audit_events": events,
    }


def advance_workflow(
    run_id: str, evidence: list[str], approved: bool = False,
    db_path: str | None = None,
) -> dict[str, Any]:
    if not evidence or any(not isinstance(item, str) or not item.strip() for item in evidence):
        raise ValueError("at least one non-empty evidence item is required")
    if len(evidence) > 50 or any(len(item) > 2000 for item in evidence):
        raise ValueError("evidence is limited to 50 items of at most 2000 characters")
    now = datetime.now(timezone.utc).isoformat()
    with _connect(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT * FROM workflow_runs WHERE run_id=?", (run_id,)).fetchone()
        if row is None:
            raise KeyError("workflow run not found")
        if row["status"] != "active":
            raise ValueError("workflow is not active")
        index = row["stage_index"]
        stage_id = STAGE_IDS[index]
        if stage_id == "human_review" and not approved:
            raise ValueError("explicit human approval is required to complete human_review")
        events = json.loads(row["events"])
        events.append({
            "event": "stage_completed", "stage": stage_id, "at": now,
            "evidence": [item.strip() for item in evidence],
            "approval_recorded": bool(approved) if stage_id == "human_review" else False,
        })
        next_index = index + 1
        status = "completed" if next_index == len(STAGES) else "active"
        if status == "completed":
            events.append({"event": "workflow_completed", "at": now})
        conn.execute(
            "UPDATE workflow_runs SET status=?, stage_index=?, updated_at=?, events=? WHERE run_id=?",
            (status, next_index, now, json.dumps(events, separators=(",", ":")), run_id),
        )
    return get_workflow(run_id, db_path)
