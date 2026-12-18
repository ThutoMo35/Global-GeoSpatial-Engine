"""Portable, dependency-light hardware discovery and conservative runtime sizing.

Only capability classes and resource totals are exposed; no serial numbers, MAC
addresses, hostnames, or device identifiers are collected.
"""
from __future__ import annotations

import importlib.util
from functools import lru_cache
import os
import platform
import shutil
import sys
from pathlib import Path
from typing import Any


def _read_int(path: str) -> int | None:
    try:
        value = Path(path).read_text(encoding="ascii").strip()
        if value in {"", "max"}:
            return None
        number = int(value)
        return number if number > 0 else None
    except (OSError, ValueError):
        return None


def _physical_memory_bytes() -> int | None:
    """Best-effort memory total, respecting Linux container/cgroup limits."""
    total = None
    if hasattr(os, "sysconf"):
        try:
            pages = os.sysconf("SC_PHYS_PAGES")
            page_size = os.sysconf("SC_PAGE_SIZE")
            if pages > 0 and page_size > 0:
                total = int(pages * page_size)
        except (ValueError, OSError, TypeError):
            pass
    limits = [
        _read_int("/sys/fs/cgroup/memory.max"),
        _read_int("/sys/fs/cgroup/memory/memory.limit_in_bytes"),
    ]
    usable_limits = [limit for limit in limits if limit and limit < 1 << 60]
    if total and usable_limits:
        total = min(total, min(usable_limits))
    elif not total and usable_limits:
        total = min(usable_limits)
    return total


def _cpu_quota_count() -> int | None:
    """Read cgroup CPU quota where present; otherwise defer to os.cpu_count."""
    try:
        quota, period = Path("/sys/fs/cgroup/cpu.max").read_text(encoding="ascii").split()[:2]
        if quota != "max":
            return max(1, int(int(quota) / int(period) + 0.999))
    except (OSError, ValueError, ZeroDivisionError):
        pass
    try:
        quota = int(Path("/sys/fs/cgroup/cpu/cpu.cfs_quota_us").read_text().strip())
        period = int(Path("/sys/fs/cgroup/cpu/cpu.cfs_period_us").read_text().strip())
        if quota > 0 and period > 0:
            return max(1, int(quota / period + 0.999))
    except (OSError, ValueError, ZeroDivisionError):
        pass
    return None


def _gpu_capabilities() -> dict[str, Any]:
    """Detect accelerator interfaces without executing vendor commands or drivers."""
    nvidia = any(Path("/dev").glob("nvidia[0-9]*")) or Path("/dev/nvidiactl").exists()
    dri = Path("/dev/dri").is_dir() and any(Path("/dev/dri").glob("renderD*"))
    modules = {}
    for name in ("torch", "cupy", "tensorflow", "onnxruntime"):
        try:
            modules[name] = importlib.util.find_spec(name) is not None
        except (ImportError, ValueError, ModuleNotFoundError):
            modules[name] = False
    return {
        "nvidia_device_interface": bool(nvidia),
        "generic_dri_render_interface": bool(dri),
        "runtime_packages": modules,
        "usable_accelerator": False,
        "notice": "Device interfaces and packages are hints only; GPU execution requires runtime/driver validation.",
    }


@lru_cache(maxsize=1)
def hardware_profile() -> dict[str, Any]:
    """Return a privacy-conscious hardware profile and conservative resource budget."""
    logical = max(1, os.cpu_count() or 1)
    quota = _cpu_quota_count()
    effective = min(logical, quota) if quota else logical
    memory = _physical_memory_bytes()
    disk = shutil.disk_usage(Path.cwd())
    memory_gib = memory / (1024 ** 3) if memory else None
    if effective <= 2 or (memory_gib is not None and memory_gib < 4):
        tier = "compact"
    elif effective <= 4 or (memory_gib is not None and memory_gib < 8):
        tier = "balanced"
    else:
        tier = "performance"
    worker_limit = max(1, min(effective, 2 if tier == "compact" else 4 if tier == "balanced" else 8))
    memory_budget = int(memory * 0.25) if memory else None
    optional = {}
    for name in ("numpy", "scipy", "rasterio", "xarray", "geopandas", "pyogrio", "psutil"):
        try:
            optional[name] = importlib.util.find_spec(name) is not None
        except (ImportError, ValueError, ModuleNotFoundError):
            optional[name] = False
    return {
        "schema_version": "1.0",
        "hardware": {
            "os": platform.system() or sys.platform,
            "os_release": platform.release() or None,
            "architecture": platform.machine() or "unknown",
            "python": platform.python_version(),
            "logical_cpu_count": logical,
            "effective_cpu_count": effective,
            "memory_total_bytes": memory,
            "storage_total_bytes": disk.total,
            "storage_free_bytes": disk.free,
            "gpu": _gpu_capabilities(),
        },
        "profile": tier,
        "resource_budget": {
            "recommended_worker_limit": worker_limit,
            "memory_budget_bytes": memory_budget,
            "parallel_processing": effective > 1,
            "large_raster_default": tier == "performance" and memory_gib is not None and memory_gib >= 8,
            "batch_processing": tier != "compact",
        },
        "optional_capabilities": optional,
        "adaptation": {
            "strategy": "conservative",
            "fallback": "CPU and bounded-memory processing",
            "runtime_auto_install": False,
            "automatic_overclock_or_device_reconfiguration": False,
        },
        "privacy": "No hostname, serial number, MAC address, device ID, or user files are collected.",
    }


def compatibility_manifest() -> dict[str, Any]:
    """Describe supported deployment classes without claiming universal drivers."""
    return {
        "status": "portable",
        "supported_host_classes": [
            "Linux", "Windows", "macOS", "Android-hosted Python environments",
            "containers", "virtual machines", "cloud instances",
        ],
        "interfaces": ["web browser", "HTTP API", "Python runtime"],
        "device_adaptation": [
            "responsive browser layout",
            "client-side capability-aware presentation",
            "server-side CPU and container memory budgeting",
            "optional geospatial/scientific dependency detection",
            "CPU fallback when GPU acceleration is unavailable",
        ],
        "requirements": {
            "python": "3.11 or newer for the backend",
            "browser": "modern standards-compliant browser with JavaScript enabled",
            "network": "HTTP access to the GGE server; offline features depend on local data and deployment",
        },
        "limitations": [
            "A browser cannot reliably disclose full device hardware or installed drivers.",
            "Server hardware detection describes the server/container, not the connected user's device.",
            "GPU presence is advisory; actual acceleration must pass workload-specific driver/runtime tests.",
            "USB, Bluetooth, sensors and specialist peripherals require supported OS permissions and drivers.",
        ],
    }
