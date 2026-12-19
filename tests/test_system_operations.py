import os
import time

from app.core import system_ops


def test_diagnostics_returns_operational_status_and_scope():
    result = system_ops.system_diagnostics()
    assert result["status"] in {"healthy", "degraded", "unhealthy"}
    assert isinstance(result["ready"], bool)
    assert "runtime" in result
    assert "storage" in result
    assert "optional_modules" in result
    assert "hardware" in result
    assert result["hardware"]["profile"] in {"compact", "balanced", "performance"}
    assert "external provider" in result["scope"]


def test_compact_runtime_only_runs_python_garbage_collection():
    result = system_ops.compact_runtime()
    assert result["status"] == "completed"
    assert result["collected_objects"] >= 0
    assert "not attempted" in result["notice"]


def test_cleanup_is_preview_only_by_default(tmp_path, monkeypatch):
    scratch = tmp_path / "temp"
    scratch.mkdir()
    old_file = scratch / "old.tmp"
    old_file.write_text("safe-to-remove")
    old_time = time.time() - system_ops.MIN_FILE_AGE_SECONDS - 10
    os.utime(old_file, (old_time, old_time))
    monkeypatch.setattr(system_ops, "CLEANUP_DIRS", (scratch,))
    result = system_ops.cleanup_temporary_files()
    assert result["mode"] == "preview"
    assert result["candidate_files"] == 1
    assert old_file.exists()


def test_cleanup_executes_only_old_files_in_approved_scratch(tmp_path, monkeypatch):
    scratch = tmp_path / "temp"
    scratch.mkdir()
    old_file = scratch / "old.tmp"
    recent_file = scratch / "recent.tmp"
    old_file.write_text("old")
    recent_file.write_text("recent")
    old_time = time.time() - system_ops.MIN_FILE_AGE_SECONDS - 10
    os.utime(old_file, (old_time, old_time))
    monkeypatch.setattr(system_ops, "CLEANUP_DIRS", (scratch,))
    result = system_ops.cleanup_temporary_files(dry_run=False)
    assert result["mode"] == "executed"
    assert result["removed_files"] == 1
    assert result["removed_bytes"] == 3
    assert not old_file.exists()
    assert recent_file.exists()
