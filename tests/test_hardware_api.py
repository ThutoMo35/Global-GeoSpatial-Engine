from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import app

client = TestClient(app)


def test_public_compatibility_manifest_does_not_require_maintenance_token():
    response = client.get("/api/v1/system/capabilities")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "portable"
    assert "supported_host_classes" in payload
    assert "limitations" in payload


def test_hardware_profile_requires_maintenance_token(monkeypatch):
    monkeypatch.setattr(settings, "maintenance_token", "test-hardware-secret")
    assert client.get("/api/v1/system/hardware").status_code == 403


def test_hardware_profile_returns_server_profile_with_valid_token(monkeypatch):
    monkeypatch.setattr(settings, "maintenance_token", "test-hardware-secret")
    response = client.get(
        "/api/v1/system/hardware",
        headers={"X-GGE-Maintenance-Token": "test-hardware-secret"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["profile"] in {"compact", "balanced", "performance"}
    assert "resource_budget" in payload
    assert "privacy" in payload


def test_hardware_diagnostics_disabled_without_maintenance_configuration(monkeypatch):
    monkeypatch.setattr(settings, "maintenance_token", "")
    response = client.get(
        "/api/v1/system/hardware",
        headers={"X-GGE-Maintenance-Token": "anything"},
    )
    assert response.status_code == 503
