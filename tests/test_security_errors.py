from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_includes_security_headers_and_request_id():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.headers.get("x-request-id")
    assert response.headers.get("x-content-type-options") == "nosniff"
    assert response.headers.get("x-frame-options") == "DENY"


def test_not_found_uses_standard_error_envelope():
    response = client.get("/does-not-exist")
    assert response.status_code == 404
    body = response.json()["error"]
    assert body["code"] == "HTTP_404"
    assert body["request_id"] == response.headers["x-request-id"]


def test_validation_error_does_not_echo_submitted_value():
    response = client.post("/api/v1/spatial/summary", json={"type": "not-a-collection"})
    assert response.status_code == 422
    body = response.json()["error"]
    assert body["code"] == "VALIDATION_ERROR"
    assert "not-a-collection" not in response.text
