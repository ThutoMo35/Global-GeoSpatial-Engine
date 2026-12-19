from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import app

client = TestClient(app)


def test_liveness_endpoint_is_independent_of_optional_services():
    response = client.get("/health/live")
    assert response.status_code == 200
    assert response.json()["status"] == "alive"


def test_system_diagnostics_requires_maintenance_token(monkeypatch):
    monkeypatch.setattr(settings, "maintenance_token", "test-maintenance-secret")
    response = client.get("/api/v1/system/diagnostics")
    assert response.status_code == 403


def test_system_diagnostics_accepts_configured_token(monkeypatch):
    monkeypatch.setattr(settings, "maintenance_token", "test-maintenance-secret")
    response = client.get(
        "/api/v1/system/diagnostics",
        headers={"X-GGE-Maintenance-Token": "test-maintenance-secret"},
    )
    assert response.status_code == 200
    assert "optional_modules" in response.json()


def test_maintenance_disabled_without_token_configuration(monkeypatch):
    monkeypatch.setattr(settings, "maintenance_token", "")
    response = client.post(
        "/api/v1/system/maintenance/compact",
        headers={"X-GGE-Maintenance-Token": "anything"},
    )
    assert response.status_code == 503
