"""Small, dependency-free operational diagnostics and safe maintenance helpers."""
from __future__ import annotations

import gc
import importlib.util
import os
import shutil
import sys
import time
from pathlib import Path
from typing import Any

from app.services.hardware_compatibility import hardware_profile

PROJECT_ROOT = Path(__file__).resolve().parents[2]
_STARTED_AT = time.monotonic()
OPTIONAL_MODULES = ("numpy", "scipy", "rasterio", "xarray", "geopandas", "pyogrio")
CATALOGUES = (
    "environmental_datasets.json",
    "environmental_indicators.json",
    "research_sources.json",
)
CLEANUP_DIRS = (PROJECT_ROOT / "temp", PROJECT_ROOT / "data" / "tmp")
MAX_SCAN_ENTRIES = 2000
MAX_DELETE_FILES = 100
MAX_DELETE_BYTES = 100 * 1024 * 1024
MIN_FILE_AGE_SECONDS = 14 * 24 * 60 * 60


def _optional_module_status() -> dict[str, bool]:
    status: dict[str, bool] = {}
    for name in OPTIONAL_MODULES:
        try:
            status[name] = importlib.util.find_spec(name) is not None
        except (ImportError, ValueError, ModuleNotFoundError):
            status[name] = False
    return status


def system_diagnostics() -> dict[str, Any]:
    """Return bounded local diagnostics; do not probe external services or expose secrets."""
    errors: list[str] = []
    warnings: list[str] = []
    catalog_dir = PROJECT_ROOT / "catalog"
    catalog_status: dict[str, str] = {}

    if not PROJECT_ROOT.is_dir():
        errors.append("project_root_missing")
    if not catalog_dir.is_dir():
        warnings.append("catalog_directory_missing")
    else:
        for name in CATALOGUES:
            path = catalog_dir / name
            if not path.is_file():
                catalog_status[name] = "missing"
                warnings.append(f"catalogue_missing:{name}")
                continue
            try:
                import json

                payload = json.loads(path.read_text(encoding="utf-8"))
                if not isinstance(payload, dict):
                    raise ValueError("catalogue root must be an object")
                catalog_status[name] = "valid"
            except (OSError, UnicodeError, ValueError):
                catalog_status[name] = "invalid"
                errors.append(f"catalogue_invalid:{name}")

    try:
        usage = shutil.disk_usage(PROJECT_ROOT)
        disk = {
            "total_bytes": usage.total,
            "free_bytes": usage.free,
            "free_percent": round((usage.free / usage.total) * 100, 2) if usage.total else None,
        }
        if usage.total and usage.free / usage.total < 0.05:
            warnings.append("disk_space_below_5_percent")
    except OSError:
        disk = {"status": "unavailable"}
        warnings.append("disk_usage_unavailable")

    optional_modules = _optional_module_status()
    missing_optional = [name for name, present in optional_modules.items() if not present]
    if missing_optional:
        warnings.append("optional_modules_unavailable:" + ",".join(missing_optional))

    try:
        thread_count = len(os.listdir("/proc/self/task")) if Path("/proc/self/task").is_dir() else None
    except OSError:
        thread_count = None

    return {
        "status": "unhealthy" if errors else "degraded" if warnings else "healthy",
        "ready": not errors,
        "errors": errors,
        "warnings": warnings,
        "runtime": {
            "python": sys.version.split()[0],
            "platform": sys.platform,
            "process_id": os.getpid(),
            "uptime_seconds": round(time.monotonic() - _STARTED_AT, 2),
            "thread_count": thread_count,
            "garbage_collected_objects": gc.get_count(),
        },
        "storage": {"project_root": str(PROJECT_ROOT), "disk": disk, "catalogues": catalog_status},
        "optional_modules": optional_modules,
        "hardware": hardware_profile(),
        "scope": "Local process and catalogue checks only; no external providers, databases, licence compliance or data-freshness validation.",
    }


def compact_runtime() -> dict[str, int | str]:
    """Reclaim unreachable Python objects; this is not filesystem defragmentation."""
    before = gc.get_count()
    collected = gc.collect()
    after = gc.get_count()
    return {
        "status": "completed",
        "collected_objects": collected,
        "gc_counts_before": str(before),
        "gc_counts_after": str(after),
        "notice": "Python garbage collection only. Filesystem/database defragmentation is not attempted.",
    }


def cleanup_temporary_files(*, dry_run: bool = True) -> dict[str, Any]:
    """Preview or remove old regular files from two fixed GGE scratch directories only."""
    now = time.time()
    scanned = 0
    candidates: list[Path] = []
    total_bytes = 0
    truncated = False

    for base in CLEANUP_DIRS:
        if not base.exists() or base.is_symlink() or not base.is_dir():
            continue
        for current, dirs, files in os.walk(base, followlinks=False):
            current_path = Path(current)
            dirs[:] = [name for name in dirs if not (current_path / name).is_symlink()]
            for filename in files:
                scanned += 1
                if scanned > MAX_SCAN_ENTRIES:
                    truncated = True
                    break
                candidate = current_path / filename
                try:
                    if candidate.is_symlink() or not candidate.is_file():
                        continue
                    resolved = candidate.resolve(strict=True)
                    resolved.relative_to(base.resolve(strict=True))
                    stat = candidate.stat(follow_symlinks=False)
                    if now - stat.st_mtime < MIN_FILE_AGE_SECONDS:
                        continue
                    if len(candidates) >= MAX_DELETE_FILES or total_bytes + stat.st_size > MAX_DELETE_BYTES:
                        truncated = True
                        continue
                    candidates.append(candidate)
                    total_bytes += stat.st_size
                except (OSError, ValueError):
                    continue
            if truncated and scanned > MAX_SCAN_ENTRIES:
                break
        if scanned > MAX_SCAN_ENTRIES:
            break

    removed = 0
    removed_bytes = 0
    failures = 0
    if not dry_run:
        for candidate in candidates:
            try:
                size = candidate.stat(follow_symlinks=False).st_size
                candidate.unlink()
                removed += 1
                removed_bytes += size
            except OSError:
                failures += 1

    return {
        "mode": "preview" if dry_run else "executed",
        "scanned_entries": min(scanned, MAX_SCAN_ENTRIES),
        "candidate_files": len(candidates),
        "candidate_bytes": total_bytes,
        "removed_files": removed,
        "removed_bytes": removed_bytes,
        "failures": failures,
        "scan_truncated": truncated,
        "dry_run_default": True,
        "protected_paths": ["all paths outside GGE temp/ and GGE data/tmp/", "symlinks", "directories", "recent files"],
        "limits": {
            "max_scan_entries": MAX_SCAN_ENTRIES,
            "max_delete_files": MAX_DELETE_FILES,
            "max_delete_bytes": MAX_DELETE_BYTES,
            "minimum_age_days": 14,
        },
    }
