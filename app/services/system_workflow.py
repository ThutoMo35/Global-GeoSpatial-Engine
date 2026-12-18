"""Persistent linear and dynamic evidence-gated GGE workflow engine."""
from __future__ import annotations

import json
import os
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

STAGES = [
    {"id": "intake", "name": "Project intake", "purpose": "Define question, area, period, scope and intended decision.", "next": ["acquire_data"]},
    {"id": "acquire_data", "name": "Data acquisition", "purpose": "Identify licensed sources and retain original records.", "next": ["qa_qc"]},
    {"id": "qa_qc", "name": "Provenance and QA/QC", "purpose": "Validate source, timestamps, units, CRS, completeness and uncertainty.", "next": ["harmonize", "independent_validate"]},
    {"id": "harmonize", "name": "Harmonisation", "purpose": "Align schemas, units, CRS and temporal resolution.", "next": ["analyze"]},
    {"id": "analyze", "name": "Spatial and scientific analysis", "purpose": "Run selected deterministic GIS, statistical or scientific analyses.", "next": ["independent_validate"]},
    {"id": "independent_validate", "name": "Independent validation", "purpose": "Cross-check methods, assumptions, calculations and uncertainty.", "next": ["human_review"]},
    {"id": "human_review", "name": "Human review and approval", "purpose": "A qualified reviewer assesses evidence and intended use.", "next": ["publish"]},
    {"id": "publish", "name": "Report and publish", "purpose": "Generate versioned outputs with provenance and limitations.", "next": ["archive"]},
    {"id": "archive", "name": "Archive and close", "purpose": "Retain reproducible inputs, outputs and audit history.", "next": []},
]
STAGE_IDS = [stage["id"] for stage in STAGES]
STAGE_MAP = {stage["id"]: stage for stage in STAGES}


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
    columns = {row["name"] for row in conn.execute("PRAGMA table_info(workflow_runs)")}
    migrations = {
        "workflow_mode": "TEXT NOT NULL DEFAULT 'linear'",
        "workflow_definition": "TEXT",
        "current_stage": "TEXT",
        "completed_stages": "TEXT NOT NULL DEFAULT '[]'",
    }
    for name, declaration in migrations.items():
        if name not in columns:
            conn.execute(f"ALTER TABLE workflow_runs ADD COLUMN {name} {declaration}")
    # Migrate legacy sequential runs without losing their actual progress.
    legacy = conn.execute(
        "SELECT run_id, stage_index, current_stage, completed_stages FROM workflow_runs"
    ).fetchall()
    for row in legacy:
        index = min(row["stage_index"], len(STAGE_IDS))
        if row["current_stage"] is None:
            current = STAGE_IDS[index] if index < len(STAGE_IDS) else None
            conn.execute(
                "UPDATE workflow_runs SET current_stage=? WHERE run_id=?",
                (current, row["run_id"]),
            )
        if row["completed_stages"] == "[]" and index > 0:
            conn.execute(
                "UPDATE workflow_runs SET completed_stages=? WHERE run_id=?",
                (json.dumps(STAGE_IDS[:index]), row["run_id"]),
            )
    conn.commit()
    return conn


def _linear_definition() -> dict[str, Any]:
    stages = []
    for index, stage in enumerate(STAGES):
        stages.append({**stage, "next": [STAGE_IDS[index + 1]] if index + 1 < len(STAGE_IDS) else []})
    return {"start": STAGE_IDS[0], "stages": stages}


def _validate_definition(definition: dict[str, Any] | None) -> dict[str, Any]:
    if definition is None:
        return _linear_definition()
    if not isinstance(definition, dict) or not isinstance(definition.get("stages"), list):
        raise ValueError("dynamic definition must contain a stages list")
    stages = definition["stages"]
    if not 1 <= len(stages) <= 100:
        raise ValueError("workflow must contain between 1 and 100 stages")
    ids: set[str] = set()
    normalized = []
    for stage in stages:
        if not isinstance(stage, dict):
            raise ValueError("each stage must be an object")
        stage_id, name = stage.get("id"), stage.get("name")
        next_ids = stage.get("next", [])
        if not isinstance(stage_id, str) or not stage_id.isidentifier() or len(stage_id) > 64:
            raise ValueError("stage ids must be valid identifiers of at most 64 characters")
        if stage_id in ids:
            raise ValueError("stage ids must be unique")
        if not isinstance(name, str) or not name.strip() or len(name) > 120:
            raise ValueError("each stage requires a name of at most 120 characters")
        if not isinstance(next_ids, list) or len(next_ids) > 20 or any(not isinstance(x, str) for x in next_ids):
            raise ValueError("stage next must be a list of at most 20 stage ids")
        ids.add(stage_id)
        normalized.append({
            "id": stage_id, "name": name.strip(),
            "purpose": str(stage.get("purpose", ""))[:1000],
            "next": list(next_ids),
        })
    start = definition.get("start")
    if start not in ids:
        raise ValueError("workflow start must identify a defined stage")
    for stage in normalized:
        if len(stage["next"]) != len(set(stage["next"])) or any(x not in ids for x in stage["next"]):
            raise ValueError(f"stage {stage['id']} has invalid or duplicate transitions")
    # A dynamic workflow must be a directed acyclic graph.
    visiting: set[str] = set()
    visited: set[str] = set()
    graph = {stage["id"]: stage["next"] for stage in normalized}

    def visit(node: str) -> None:
        if node in visiting:
            raise ValueError("workflow transitions must not contain cycles")
        if node in visited:
            return
        visiting.add(node)
        for child in graph[node]:
            visit(child)
        visiting.remove(node)
        visited.add(node)

    for node in graph:
        visit(node)
    if not any(not graph[node] for node in graph):
        raise ValueError("workflow must have at least one terminal stage")
    return {"start": start, "stages": normalized}


def workflow_catalogue() -> dict[str, Any]:
    return {
        "name": "GGE end-to-end scientific project workflow",
        "version": "2.0",
        "modes": {
            "linear": "A fixed, ordered sequence with automatic next-stage progression.",
            "dynamic": "A directed acyclic graph with explicit operator-selected routing at branch points.",
        },
        "stages": STAGES,
        "controls": [
            "Original inputs are retained; transformations must be traceable.",
            "Evidence is required to complete every stage.",
            "Independent validation is distinct from analysis.",
            "Human approval is mandatory before report publication.",
            "Dynamic branches are explicit; no AI silently chooses a route.",
            "No automatic legal, environmental, engineering or statutory certification.",
        ],
        "status": "persistent_linear_and_dynamic_workflow_engine",
    }


def create_workflow(
    project: str, objective: str, db_path: str | None = None,
    mode: str = "linear", definition: dict[str, Any] | None = None,
) -> dict[str, Any]:
    project, objective = project.strip(), objective.strip()
    if not project or not objective:
        raise ValueError("project and objective are required")
    if len(project) > 200 or len(objective) > 2000:
        raise ValueError("project or objective exceeds the allowed length")
    if mode not in {"linear", "dynamic"}:
        raise ValueError("mode must be linear or dynamic")
    graph = _validate_definition(definition) if mode == "dynamic" else _linear_definition()
    now = datetime.now(timezone.utc).isoformat()
    run_id = str(uuid.uuid4())
    first = graph["start"]
    events = [{"event": "created", "stage": first, "mode": mode, "at": now}]
    with _connect(db_path) as conn:
        conn.execute(
            """INSERT INTO workflow_runs
            (run_id, project, objective, status, stage_index, created_at, updated_at, events,
             workflow_mode, workflow_definition, current_stage, completed_stages)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (run_id, project, objective, "active", 0, now, now,
             json.dumps(events, separators=(",", ":")), mode,
             json.dumps(graph, separators=(",", ":")), first, "[]"),
        )
    return get_workflow(run_id, db_path)


def get_workflow(run_id: str, db_path: str | None = None) -> dict[str, Any]:
    with _connect(db_path) as conn:
        row = conn.execute("SELECT * FROM workflow_runs WHERE run_id=?", (run_id,)).fetchone()
    if row is None:
        raise KeyError("workflow run not found")
    events = json.loads(row["events"])
    graph = json.loads(row["workflow_definition"]) if row["workflow_definition"] else _linear_definition()
    completed = json.loads(row["completed_stages"])
    return {
        "run_id": row["run_id"], "project": row["project"], "objective": row["objective"],
        "mode": row["workflow_mode"], "status": row["status"],
        "current_stage": row["current_stage"], "completed_stages": completed,
        "available_transitions": next(
            (stage["next"] for stage in graph["stages"] if stage["id"] == row["current_stage"]), []
        ),
        "definition": graph, "created_at": row["created_at"], "updated_at": row["updated_at"],
        "audit_events": events,
    }


def advance_workflow(
    run_id: str, evidence: list[str], approved: bool = False,
    db_path: str | None = None, next_stage: str | None = None,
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
        graph = json.loads(row["workflow_definition"]) if row["workflow_definition"] else _validate_definition(None)
        current = row["current_stage"] or STAGE_IDS[0]
        stage = next((item for item in graph["stages"] if item["id"] == current), None)
        if stage is None:
            raise ValueError("workflow current stage is invalid")
        if current == "human_review" and not approved:
            raise ValueError("explicit human approval is required to complete human_review")
        choices = stage["next"]
        if len(choices) > 1 and next_stage is None:
            raise ValueError("next_stage is required at a dynamic branch point")
        target = next_stage if next_stage is not None else (choices[0] if choices else None)
        if target is not None and target not in choices:
            raise ValueError("next_stage is not an allowed transition from the current stage")
        events = json.loads(row["events"])
        completed = json.loads(row["completed_stages"])
        completed.append(current)
        events.append({
            "event": "stage_completed", "stage": current, "at": now,
            "evidence": [item.strip() for item in evidence],
            "approval_recorded": bool(approved) if current == "human_review" else False,
            "selected_next_stage": target,
        })
        status = "completed" if target is None else "active"
        if status == "completed":
            events.append({"event": "workflow_completed", "at": now})
        conn.execute(
            """UPDATE workflow_runs SET status=?, stage_index=?, current_stage=?,
            completed_stages=?, updated_at=?, events=? WHERE run_id=?""",
            (status, len(completed), target, json.dumps(completed), now,
             json.dumps(events, separators=(",", ":")), run_id),
        )
    return get_workflow(run_id, db_path)
