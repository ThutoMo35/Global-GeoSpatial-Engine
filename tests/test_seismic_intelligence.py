import math

import pytest

from app.services.seismic_intelligence import (
    analyse_aftershock_decay,
    fetch_usgs_events,
    normalize_usgs_feature,
    seismic_analysis,
    seismic_statistics,
)


def _event(index, magnitude=3.0, day=1):
    from datetime import datetime, timedelta, timezone
    stamp = datetime(2020, 1, 1, tzinfo=timezone.utc) + timedelta(days=day + index)
    return {
        "id": f"evt-{index}", "observed_at": stamp.isoformat(),
        "longitude": 25.0, "latitude": -25.0, "depth_km": 10.0,
        "magnitude": magnitude, "magnitude_type": "ml",
    }


def test_usgs_feature_normalization_preserves_provenance_and_coordinates():
    feature = {
        "id": "us123", "properties": {"time": 1700000000000, "mag": 4.2,
        "magType": "mb", "place": "test location", "status": "reviewed"},
        "geometry": {"type": "Point", "coordinates": [25.2, -24.9, 12.0]},
    }
    event = normalize_usgs_feature(feature)
    assert event["id"] == "us123"
    assert event["longitude"] == 25.2
    assert event["depth_km"] == 12.0
    assert event["magnitude_type"] == "mb"
    assert event["source"] == "USGS ComCat FDSN Event API"


def test_usgs_normalization_rejects_invalid_coordinates():
    feature = {"id":"bad","properties":{"time":1700000000000,"mag":3},
               "geometry":{"coordinates":[250,0,10]}}
    with pytest.raises(ValueError):
        normalize_usgs_feature(feature)


def test_gutenberg_richter_b_value_requires_sufficient_complete_sample():
    events = [_event(i, 3.0 + (i % 8) * 0.1) for i in range(30)]
    result = seismic_statistics(events, completeness_magnitude=3.0, observation_years=10)
    assert result["b_value"] is not None
    assert result["b_value"] > 0
    assert result["annual_rate_above_completeness"] == 3
    assert math.isclose(result["poisson_probability_next_year"], 1-math.exp(-3))


def test_small_catalogue_does_not_claim_b_value():
    result = seismic_statistics([_event(1),_event(2)], completeness_magnitude=2.5)
    assert result["b_value"] is None
    assert result["b_value_status"] == "insufficient_complete_events"


def test_energy_and_moment_outputs_are_positive_for_valid_events():
    event = _event(1, 5.0)
    event["magnitude_type"] = "mw"
    result = seismic_statistics([event])
    assert result["seismic_moment_nm_sum"] > 0
    assert result["radiated_energy_j_sum_approx"] > 0


def test_aftershock_fit_reports_insufficient_sample_instead_of_false_forecast():
    result = analyse_aftershock_decay([_event(i) for i in range(4)], "2020-01-01T00:00:00+00:00")
    assert result["status"] == "insufficient_aftershock_observations"
    assert result["p"] is None


def test_seismic_analysis_always_discloses_prediction_limitations():
    result = seismic_analysis([_event(1)])
    assert result["status"] == "descriptive_and_exploratory"
    assert any("No exact earthquake prediction" in x for x in result["limitations"])


def test_usgs_poll_requires_explicit_time_window():
    with pytest.raises(ValueError):
        fetch_usgs_events({"minmagnitude": 3})


def test_forecast_verification_reports_proper_scores_and_contingency_metrics():
    from app.services.seismic_intelligence import forecast_verification
    result = forecast_verification([0.9, 0.8, 0.2, 0.1], [1, 1, 0, 0])
    assert result["brier_score"] < 0.1
    assert result["confusion_matrix"]["true_positive"] == 2
    assert result["critical_success_index"] == 1
    assert result["probability_of_detection_recall"] == 1


def test_forecast_verification_rejects_invalid_probabilities_and_lengths():
    from app.services.seismic_intelligence import forecast_verification
    with pytest.raises(ValueError):
        forecast_verification([0.1], [0, 1])
    with pytest.raises(ValueError):
        forecast_verification([1.2], [1])


def test_usgs_query_rejects_reversed_time_window():
    with pytest.raises(ValueError):
        fetch_usgs_events({"starttime":"2026-12-18","endtime":"2026-01-01"})


def test_mixed_magnitude_scales_suppress_b_value_and_poisson_rate():
    events = [_event(i, 3.0 + (i % 5) * 0.1) for i in range(25)]
    events[-1]["magnitude_type"] = "mb"
    result = seismic_statistics(events, completeness_magnitude=2.5, observation_years=10)
    assert result["b_value"] is None
    assert result["b_value_status"] == "mixed_magnitude_scales_require_homogenisation"
    assert "annual_rate_above_completeness" not in result


def test_canonical_event_validation_requires_time_and_magnitude_scale():
    from app.services.seismic_intelligence import validate_seismic_event_record
    record = {
        "id":"manual-1", "observed_at":"2026-12-18T10:00:00Z",
        "longitude":25.3, "latitude":-24.9, "depth_km":8,
        "magnitude":4.1,
    }
    with pytest.raises(ValueError, match="Magnitude scale/type"):
        validate_seismic_event_record(record)
    record["magnitude_type"] = "Mw"
    clean = validate_seismic_event_record(record)
    assert clean["longitude"] == 25.3


def test_usgs_provider_adapter_normalises_mock_geojson_without_network(monkeypatch):
    import app.services.seismic_intelligence as module

    class FakeResponse:
        url = "https://earthquake.usgs.gov/fdsnws/event/1/query?format=geojson"
        def raise_for_status(self):
            return None
        def json(self):
            return {
                "type":"FeatureCollection","metadata":{"count":1},
                "features":[{
                    "id":"usgs-test-1",
                    "properties":{"time":1766000000000,"mag":4.4,"magType":"mb","place":"test"},
                    "geometry":{"type":"Point","coordinates":[25.0,-25.0,9.0]},
                }],
            }

    monkeypatch.setattr(module.httpx, "get", lambda *args, **kwargs: FakeResponse())
    result = module.fetch_usgs_events({"starttime":"2026-01-01","endtime":"2026-01-02"})
    assert result["count"] == 1
    assert result["events"][0]["id"] == "usgs-test-1"
    assert result["query"]["eventtype"] == "earthquake"
