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
    source["features"][0]["properties"].update({
        "source_type": "observed",
        "observation_status": "observed",
        "model": "survey-import-v1",
    })
    assert ingest_features("habitat_observations", source["features"], "synthetic_test_fixture")["inserted"] == 1
    client = TestClient(app)
    response = client.post("/api/v1/ecology/spatial/simulate", json={
        "input_layer": "habitat_observations", "as_of": "2026-12-01T00:00:00Z",
        "steps": 2, "monte_carlo_runs": 10, "persist_output": True,
        "output_layer": "ecology_model_outputs", "scenario_time": "2026-12-21T10:00:00Z"
    })
    assert response.status_code == 200
    assert response.json()["persistence"]["inserted"] == 1
    properties = response.json()["features"][0]["properties"]
    assert properties["source_type"] == "modelled"
    assert properties["observation_status"] == "modelled_not_observed"
    assert properties["model_output"] is True
    assert properties["input_source_type"] == "observed"
    assert properties["input_observation_status"] == "observed"
    assert properties["input_model"] == "survey-import-v1"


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

def test_spatial_ecology_rejects_naive_temporal_snapshot_timestamp():
    client = TestClient(app)
    response = client.post("/api/v1/ecology/spatial/simulate", json={
        "input_layer": "habitat_observations",
        "as_of": "2026-12-01T00:00:00",
        "monte_carlo_runs": 10
    })
    assert response.status_code == 422
    assert "timezone offset" in str(response.json())


def test_spatial_ecology_rejects_naive_model_output_timestamp():
    client = TestClient(app)
    response = client.post("/api/v1/ecology/spatial/simulate", json={
        "feature_collection": collection(patch("naive-time", 25.3)),
        "persist_output": True,
        "scenario_time": "2026-12-24T08:00:00",
        "monte_carlo_runs": 10
    })
    assert response.status_code == 422
    assert "timezone offset" in str(response.json())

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
def test_provenance_audit_reports_missing_source_species_and_unit_metadata():
    result = simulate_spatial_ecology(
        collection(patch("incomplete", 25.3)),
        monte_carlo_runs=10,
    )
    audit = result["provenance_audit"]
    props = result["features"][0]["properties"]
    assert audit["complete_patch_count"] == 0
    assert audit["incomplete_patch_count"] == 1
    assert "source_license" in props["provenance_missing_fields"]
    assert "species_id" in props["provenance_missing_fields"]
    assert "rainfall_unit" in props["provenance_missing_fields"]
    assert "temperature_unit" in props["provenance_missing_fields"]
    assert "vegetation_support_scale" in props["provenance_missing_fields"]
    assert audit["external_source_or_licence_verification_performed"] is False


def test_provenance_audit_counts_declared_metadata_without_claiming_verification():
    feature = patch("declared", 25.3)
    feature["properties"].update({
        "observed_at": "2026-01-01T02:00:00+02:00",
        "source_license": "CC0-1.0 (synthetic fixture)",
        "method": "synthetic test fixture",
        "species_id": "example-species",
        "response_curve_reference": "test-only illustrative parameters",
        "rainfall_period": "2026-01",
        "temperature_period": "2026-01",
        "vegetation_metric": "illustrative normalized support",
        "vegetation_source": "synthetic test fixture",
        "vegetation_processing": "pre-normalized test value",
        "rainfall_unit": "mm",
        "temperature_unit": "degC",
        "vegetation_support_scale": "0-1",
    })
    result = simulate_spatial_ecology(collection(feature), monte_carlo_runs=10)
    assert result["provenance_audit"]["complete_patch_count"] == 1
    assert result["features"][0]["properties"]["provenance_invalid_fields"] == {}
    assert result["features"][0]["properties"]["provenance_metadata_complete"] is True
    assert result["provenance_audit"]["metadata_declaration_presence_only"] is True
    assert result["provenance_audit"]["observed_at_timestamp_syntax_and_timezone_checked"] is True
    assert result["provenance_audit"]["external_source_or_licence_verification_performed"] is False


def test_provenance_audit_flags_incorrect_unit_declarations():
    feature = patch("bad-units", 25.3)
    feature["properties"].update({
        "rainfall_unit": "inches",
        "temperature_unit": "F",
        "vegetation_support_scale": "0-100",
    })
    result = simulate_spatial_ecology(collection(feature), monte_carlo_runs=10)
    mismatches = result["features"][0]["properties"]["provenance_unit_mismatches"]
    assert set(mismatches) == {
        "rainfall_unit",
        "temperature_unit",
        "vegetation_support_scale",
    }
    assert result["provenance_audit"]["complete_patch_count"] == 0



def test_provenance_audit_flags_invalid_or_timezone_naive_observed_at():
    for timestamp, reason in (
        ("not-a-timestamp", "invalid_iso8601"),
        ("2026-01-01T00:00:00", "timezone_required"),
    ):
        feature = patch("invalid-time", 25.3)
        feature["properties"].update({
            "observed_at": timestamp,
            "source_license": "CC0-1.0 (synthetic fixture)",
            "method": "synthetic test fixture",
            "species_id": "example-species",
            "response_curve_reference": "test-only illustrative parameters",
            "rainfall_period": "2026-01",
            "temperature_period": "2026-01",
            "vegetation_metric": "illustrative normalized support",
            "vegetation_source": "synthetic test fixture",
            "vegetation_processing": "pre-normalized test value",
            "rainfall_unit": "mm",
            "temperature_unit": "degC",
            "vegetation_support_scale": "0-1",
        })
        result = simulate_spatial_ecology(collection(feature), monte_carlo_runs=10)
        properties = result["features"][0]["properties"]
        assert properties["provenance_invalid_fields"]["observed_at"]["reason"] == reason
        assert properties["provenance_metadata_complete"] is False
        assert result["provenance_audit"]["complete_patch_count"] == 0
        assert result["provenance_audit"]["invalid_timestamp_patch_count"] == 1


def test_spatial_ecology_uses_latest_temporal_feature_as_of_requested_time(tmp_path, monkeypatch):
    monkeypatch.setenv("GGE_SPATIAL_HISTORY_DB", str(tmp_path / "ecology-snapshots.sqlite"))
    from app.services.temporal_layers import ingest_features

    earlier = patch("same-habitat", 25.3, rainfall=500)
    earlier["properties"]["observed_at"] = "2026-01-01T00:00:00Z"
    later = patch("same-habitat", 25.3, rainfall=10)
    later["properties"]["observed_at"] = "2026-02-01T00:00:00Z"
    inserted = ingest_features(
        "habitat_history", [earlier, later], "synthetic_snapshot_test_fixture"
    )
    assert inserted["inserted"] == 2

    client = TestClient(app)
    earlier_snapshot = client.post("/api/v1/ecology/spatial/simulate", json={
        "input_layer": "habitat_history",
        "as_of": "2026-01-15T00:00:00Z",
        "steps": 1,
        "monte_carlo_runs": 10,
    })
    later_snapshot = client.post("/api/v1/ecology/spatial/simulate", json={
        "input_layer": "habitat_history",
        "as_of": "2026-03-01T00:00:00Z",
        "steps": 1,
        "monte_carlo_runs": 10,
    })

    assert earlier_snapshot.status_code == 200
    assert later_snapshot.status_code == 200
    assert earlier_snapshot.json()["features"][0]["properties"]["rainfall_mm"] == 500
    assert later_snapshot.json()["features"][0]["properties"]["rainfall_mm"] == 10

def test_inline_model_output_labels_are_explicit_and_preserve_input_lineage():
    feature = patch("observed-input", 25.3)
    feature["properties"].update({
        "source_type": "observed",
        "observation_status": "observed",
        "model": "survey-import-v1",
    })

    result = simulate_spatial_ecology(
        collection(feature), steps=1, monte_carlo_runs=10
    )
    properties = result["features"][0]["properties"]

    assert properties["source_type"] == "modelled"
    assert properties["observation_status"] == "modelled_not_observed"
    assert properties["model_output"] is True
    assert properties["model"] == "GGE spatial patch population scenario v1"
    assert properties["input_source_type"] == "observed"
    assert properties["input_observation_status"] == "observed"
    assert properties["input_model"] == "survey-import-v1"
    assert properties["source"] == "synthetic_test_fixture"

