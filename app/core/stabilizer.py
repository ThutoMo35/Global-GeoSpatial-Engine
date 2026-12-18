"""Compatibility wrapper for the consolidated operational diagnostics."""
from __future__ import annotations

from app.core.system_ops import system_diagnostics


def runtime_diagnostics() -> dict:
    """Return the stable health-check contract used by existing health endpoints."""
    result = system_diagnostics()
    return {
        "status": "ok" if result["ready"] and not result["warnings"] else "degraded",
        "ready": result["ready"],
        "errors": result["errors"],
        "warnings": result["warnings"],
        "checks": ["project_paths", "catalogue_json_integrity", "disk_capacity", "optional_dependencies"],
        "notice": result["scope"],
    }
