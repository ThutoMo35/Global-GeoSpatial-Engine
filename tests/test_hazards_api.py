from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_hazard_model_registry_is_public_and_classified():
    response = client.get("/api/v1/hazards/models")
    assert response.status_code == 200
    data = response.json()
    assert any(x["id"] == "earthquake" for x in data["natural_hazard_models"])
    assert any(x["id"] == "psha" for x in data["seismic_theories_and_models"])
    assert "not a claim that every model is implemented" in data["guardrail"]


def test_seismic_concepts_endpoint():
    response = client.get("/api/v1/hazards/seismic/concepts")
    assert response.status_code == 200
    assert any(x["id"] == "gutenberg_richter" for x in response.json()["concepts"])


def test_seismic_ingestion_and_analysis_use_shared_workspace_ledger(monkeypatch, tmp_path):
    monkeypatch.setenv("GGE_DATA_LEDGER_DB", str(tmp_path / "seismic.sqlite3"))
    records = []
    for index in range(25):
        records.append({
            "id": f"eq-{index}", "observed_at": f"2020-01-{(index % 28)+1:02d}T00:00:00+00:00",
            "longitude": 25.0, "latitude": -25.0, "depth_km": 12.0,
            "magnitude": 3.0 + (index % 5) * 0.2, "magnitude_type": "ml",
        })
    ingest = client.post("/api/v1/hazards/seismic/ingest", json={"records": records})
    assert ingest.status_code == 200
    assert ingest.json()["inserted"] == 25

    events = client.get("/api/v1/hazards/seismic/events")
    assert events.status_code == 200
    assert events.json()["count"] == 25

    analysis = client.post("/api/v1/hazards/seismic/analyse", json={
        "completeness_magnitude": 2.5, "observation_years": 5,
    })
    assert analysis.status_code == 200
    assert analysis.json()["analysis"]["summary"]["b_value"] is not None


def test_seismic_poll_requires_explicit_window():
    response = client.post("/api/v1/hazards/seismic/poll/usgs", json={"starttime":"2020-01-01"})
    assert response.status_code == 422


def test_hazard_source_catalogue_endpoint():
    response = client.get("/api/v1/hazards/sources")
    assert response.status_code == 200
    assert any(x["id"] == "usgs_comcat" for x in response.json()["sources"])


def test_forecast_verification_api_returns_brier_and_detection_metrics():
    response = client.post("/api/v1/hazards/forecast/verify", json={
        "probabilities": [0.9, 0.8, 0.2, 0.1],
        "observations": [1, 1, 0, 0],
    })
    assert response.status_code == 200
    assert response.json()["brier_score"] < 0.1
    assert response.json()["critical_success_index"] == 1


def test_waveform_endpoint_rejects_unsupported_format_without_optional_parser():
    response = client.post(
        "/api/v1/hazards/seismic/waveforms/analyse",
        files={"file": ("notes.txt", b"not a waveform", "text/plain")},
    )
    assert response.status_code == 422


def test_usgs_poll_route_ingests_mocked_catalogue(monkeypatch, tmp_path):
    import app.api.routes.hazards as hazard_routes

    monkeypatch.setenv("GGE_DATA_LEDGER_DB", str(tmp_path / "usgs.sqlite3"))
    event = {
        "id":"usgs-api-test", "observed_at":"2026-12-18T10:00:00+00:00",
        "longitude":25.0,"latitude":-25.0,"depth_km":10.0,
        "magnitude":4.0,"magnitude_type":"mb","source":"USGS ComCat FDSN Event API",
    }
    monkeypatch.setattr(hazard_routes, "fetch_usgs_events", lambda params: {
        "provider":"USGS ComCat","provider_url":"https://example.invalid/usgs",
        "retrieved_at":"2026-12-18T10:01:00+00:00","query":params,"events":[event],
    })
    response = client.post("/api/v1/hazards/seismic/poll/usgs", json={
        "starttime":"2026-12-17T00:00:00Z","endtime":"2026-12-18T23:59:59Z",
        "minmagnitude":3.0,"dataset":"usgs_test",
    })
    assert response.status_code == 200
    assert response.json()["ingestion"]["inserted"] == 1
