from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_info_declares_foundation_status():
    response = client.get("/api/v1/info")
    assert response.status_code == 200
    assert response.json()["status"] == "foundation"


def test_geojson_summary():
    payload = {
        "type": "FeatureCollection",
        "features": [{
            "type": "Feature",
            "properties": {"name": "sample"},
            "geometry": {"type": "Point", "coordinates": [25.9, -24.6]}
        }]
    }
    response = client.post("/api/v1/spatial/summary", json=payload)
    assert response.status_code == 200
    assert response.json()["feature_count"] == 1
    assert response.json()["bbox_wgs84"] == [25.9, -24.6, 25.9, -24.6]


def test_rejects_out_of_range_coordinates():
    payload = {
        "type": "FeatureCollection",
        "features": [{
            "type": "Feature",
            "properties": {},
            "geometry": {"type": "Point", "coordinates": [250, -24]}
        }]
    }
    response = client.post("/api/v1/spatial/summary", json=payload)
    assert response.status_code == 422
