"""Lightweight runtime checks that fail safely and never block startup."""
from __future__ import annotations

import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
OPTIONAL_CATALOGUES = (
    "environmental_datasets.json",
    "environmental_indicators.json",
    "research_sources.json",
)


def runtime_diagnostics() -> dict:
    """Check essential runtime structure and catalogue integrity without side effects."""
    errors: list[str] = []
    warnings: list[str] = []
    catalog_dir = PROJECT_ROOT / "catalog"

    if not catalog_dir.is_dir():
        errors.append("catalog_directory_missing")
    else:
        for filename in OPTIONAL_CATALOGUES:
            path = catalog_dir / filename
            if not path.is_file():
                warnings.append(f"optional_catalogue_missing:{filename}")
                continue
            try:
                payload = json.loads(path.read_text(encoding="utf-8"))
                if not isinstance(payload, dict):
                    raise ValueError("catalogue root must be an object")
            except (OSError, UnicodeError, json.JSONDecodeError, ValueError):
                errors.append(f"catalogue_invalid:{filename}")

    return {
        "status": "ok" if not errors else "degraded",
        "ready": not errors,
        "errors": errors,
        "warnings": warnings,
        "checks": ["project_paths", "catalogue_json_integrity"],
        "notice": "Diagnostic checks are lightweight; they do not test external providers, databases or data freshness.",
    }
