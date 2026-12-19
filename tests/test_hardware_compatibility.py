from app.services.hardware_compatibility import (
    _cpu_quota_count,
    _physical_memory_bytes,
    compatibility_manifest,
    hardware_profile,
)


def test_hardware_profile_has_bounded_adaptive_resource_budget():
    result = hardware_profile()
    assert result["schema_version"] == "1.0"
    assert result["profile"] in {"compact", "balanced", "performance"}
    budget = result["resource_budget"]
    assert 1 <= budget["recommended_worker_limit"] <= result["hardware"]["effective_cpu_count"]
    assert budget["memory_budget_bytes"] is None or budget["memory_budget_bytes"] >= 0
    assert result["adaptation"]["runtime_auto_install"] is False


def test_container_memory_limit_is_respected(monkeypatch):
    import app.services.hardware_compatibility as module

    monkeypatch.setattr(module, "_read_int", lambda path: 2 * 1024 ** 3 if path.endswith("memory.max") else None)
    monkeypatch.setattr(module.os, "sysconf", lambda key: 16 * 1024 ** 3 if key == "SC_PHYS_PAGES" else 1)
    assert _physical_memory_bytes() == 2 * 1024 ** 3


def test_cpu_quota_is_optional_and_safe():
    quota = _cpu_quota_count()
    assert quota is None or quota >= 1


def test_compatibility_manifest_states_browser_and_gpu_limits():
    manifest = compatibility_manifest()
    assert manifest["status"] == "portable"
    assert "browser" in manifest["requirements"]
    assert any("GPU" in item for item in manifest["limitations"])
    assert "Android-hosted Python environments" in manifest["supported_host_classes"]
