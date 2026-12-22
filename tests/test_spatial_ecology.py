from fastapi.testclient import TestClient

from app.main import app
from app.services.spatial_ecology import simulate_spatial_ecology


def patch(patch_id, lon, population=100, rainfall=500, temperature=25, vegetation=0.8,
          disease=0.1, invasive=0.1):
    return {
        "type": "Feature", "id": patch_id,
        "geometry": {"type": "Polygon", "coordinates": [[
            [lon, -24.7], [lon + 0.01, -24.7], [lon + 0.01, -24.69],
            [lon, -24.69], [lon, -24.7]
        ]]},
        "properties": {
            "initial_population": population, "carrying_capacity": 200,
            "growth_rate": 0.2, "rainfall_mm": rainfall, "rainfall_optimum_mm": 500,
            "rainfall_tolerance_mm": 250, "temperature_c": temperature,
            "temperature_optimum_c": 25, "temperature_tolerance_c": 10,
            "vegetation_support": vegetation, "disease_pressure": disease,
            "invasive_pressure": invasive, "observed_at": "2026-01-01T00:00:00Z",
            "source": "synthetic_test_fixture"
        }
    }


def collection(*features):
    return {"type": "FeatureCollection", "features": list(features)}


def test_spatial_ecology_returns_map_ready_geojson_and_model_labels():
    result = simulate_spatial_ecology(collection(patch("a", 25.3), patch("b", 25.31)),
                                      steps=3, monte_carlo_runs=20, seed=11)
    assert result["type"] == "FeatureCollection"
    assert result["count"] == 2
    assert result["features"][0]["properties"]["model_output"] is True
    assert result["features"][0]["properties"]["observation_status"] == "modelled_not_observed"
    assert result["hotspots"]["type"] == "FeatureCollection"


def test_environmental_suitability_decreases_when_rainfall_far_from_optimum():
    good = simulate_spatial_ecology(collection(patch("good", 25.3, rainfall=500)),
                                    monte_carlo_runs=10)
    dry = simulate_spatial_ecology(collection(patch("dry", 25.3, rainfall=10)),
                                   monte_carlo_runs=10)
    assert good["features"][0]["properties"]["modelled_habitat_suitability"] > dry["features"][0]["properties"]["modelled_habitat_suitability"]


def test_disease_and_invasive_pressures_reduce_population():
    baseline = simulate_spatial_ecology(collection(patch("base", 25.3, disease=0, invasive=0)),
                                        steps=5, monte_carlo_runs=20)
    stressed = simulate_spatial_ecology(collection(patch("stress", 25.3, disease=1, invasive=1)),
                                        steps=5, monte_carlo_runs=20)
    assert stressed["summary"]["mean_final_population"] < baseline["summary"]["mean_final_population"]


def test_dispersal_is_bounded_and_deterministic():
    fc = collection(patch("a", 25.3), patch("b", 25.31))
    one = simulate_spatial_ecology(fc, dispersal_distance_m=5000, monte_carlo_runs=20, seed=5)
    two = simulate_spatial_ecology(fc, dispersal_distance_m=5000, monte_carlo_runs=20, seed=5)
    assert one["features"] == two["features"]
    assert one["summary"]["mean_final_population"] == two["summary"]["mean_final_population"]


def test_spatial_ecology_rejects_missing_environmental_data():
    feature = patch("bad", 25.3)
    del feature["properties"]["rainfall_mm"]
    try:
        simulate_spatial_ecology(collection(feature), monte_carlo_runs=10)
    except ValueError as exc:
        assert "rainfall_mm" in str(exc)
    else:
        raise AssertionError("Missing rainfall must not be silently imputed")


def test_spatial_ecology_api_accepts_inline_geojson():
    client = TestClient(app)
    response = client.post("/api/v1/ecology/spatial/simulate", json={
        "feature_collection": collection(patch("api", 25.3)),
        "steps": 2, "monte_carlo_runs": 10
    })
    assert response.status_code == 200
    assert response.json()["features"][0]["properties"]["model_output"] is True


def test_spatial_ecology_reads_existing_temporal_layer_and_persists_output(tmp_path, monkeypatch):
    monkeypatch.setenv("GGE_SPATIAL_HISTORY_DB", str(tmp_path / "ecology.sqlite"))
    from app.services.temporal_layers import ingest_features
    source = collection(patch("layer-patch", 25.3))
    assert ingest_features("habitat_observations", source["features"], "synthetic_test_fixture")["inserted"] == 1
    client = TestClient(app)
    response = client.post("/api/v1/ecology/spatial/simulate", json={
        "input_layer": "habitat_observations", "as_of": "2026-12-01T00:00:00Z",
        "steps": 2, "monte_carlo_runs": 10, "persist_output": True,
        "output_layer": "ecology_model_outputs", "scenario_time": "2026-12-21T10:00:00Z"
    })
    assert response.status_code == 200
    assert response.json()["persistence"]["inserted"] == 1
    assert response.json()["features"][0]["properties"]["observation_status"] == "modelled_not_observed"


def test_spatial_ecology_requires_one_input_source():
    client = TestClient(app)
    response = client.post("/api/v1/ecology/spatial/simulate", json={"monte_carlo_runs": 10})
    assert response.status_code == 422


def test_dispersal_moves_population_only_within_geodesic_limit():
    source = patch("source", 25.3, population=200)
    destination = patch("destination", 25.31, population=0)
    for feature in (source, destination):
        feature["properties"]["growth_rate"] = 0
        feature["properties"]["disease_pressure"] = 0
        feature["properties"]["invasive_pressure"] = 0
    nearby = simulate_spatial_ecology(
        collection(source, destination), steps=1, dispersal_fraction=0.2,
        dispersal_distance_m=5000, monte_carlo_runs=20, uncertainty_fraction=0, seed=3
    )
    distant = simulate_spatial_ecology(
        collection(source, destination), steps=1, dispersal_fraction=0.2,
        dispersal_distance_m=100, monte_carlo_runs=20, uncertainty_fraction=0, seed=3
    )
    nearby_values = [f["properties"]["modelled_population_mean"] for f in nearby["features"]]
    distant_values = [f["properties"]["modelled_population_mean"] for f in distant["features"]]
    assert nearby_values[0] < 200 and nearby_values[1] > 0
    assert distant_values == [200, 0]


def test_spatial_ecology_rejects_polygon_outside_wgs84():
    feature = patch("outside", 25.3)
    feature["geometry"]["coordinates"][0] = [[point[0] + 200, point[1]] for point in feature["geometry"]["coordinates"][0]]
    try:
        simulate_spatial_ecology(collection(feature), monte_carlo_runs=10)
    except ValueError as exc:
        assert "WGS84" in str(exc)
    else:
        raise AssertionError("Out-of-range coordinates must be rejected")


def test_spatial_ecology_rejects_persisting_into_input_layer():
    client = TestClient(app)
    response = client.post("/api/v1/ecology/spatial/simulate", json={
        "input_layer": "habitat_observations",
        "as_of": "2026-12-01T00:00:00Z",
        "persist_output": True,
        "output_layer": "habitat_observations",
        "scenario_time": "2026-12-21T10:00:00Z",
        "monte_carlo_runs": 10
    })
    assert response.status_code == 422

def test_dispersal_conserves_total_population_without_growth_or_pressure():
    features = [
        patch("source", 25.3, population=200),
        patch("destination-a", 25.31, population=0),
        patch("destination-b", 25.32, population=0),
    ]
    for feature in features:
        feature["properties"]["growth_rate"] = 0
        feature["properties"]["disease_pressure"] = 0
        feature["properties"]["invasive_pressure"] = 0

    result = simulate_spatial_ecology(
        collection(*features),
        steps=4,
        dispersal_fraction=0.2,
        dispersal_distance_m=5000,
        monte_carlo_runs=20,
        uncertainty_fraction=0,
        seed=7,
    )

    final_total = sum(
        feature["properties"]["modelled_population_mean"] for feature in result["features"]
    )
    assert abs(final_total - 200) < 1e-8
