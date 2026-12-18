import pytest
from app.services.environmental_health import provider_catalog, scenario_probability

def test_provider_catalog_distinguishes_live_and_catalogue_only():
    result = provider_catalog()
    providers = {p["id"]: p for p in result["providers"]}
    assert providers["openaq"]["status"] == "live_adapter"
    assert providers["who_gho"]["status"] == "live_adapter"
    assert providers["who_air_quality"]["status"] == "catalogue_only"

def test_scenario_probability_is_reproducible_and_bounded():
    a = scenario_probability(low=2, central=5, high=10, threshold=7, samples=5000, seed=7)
    b = scenario_probability(low=2, central=5, high=10, threshold=7, samples=5000, seed=7)
    assert a == b
    assert 0 <= a["probability_exceed_threshold"] <= 1
    assert a["distribution"]["p05"] <= a["distribution"]["p50"] <= a["distribution"]["p95"]

def test_scenario_rejects_invalid_bounds_and_sample_count():
    with pytest.raises(ValueError):
        scenario_probability(low=5, central=2, high=10, threshold=7)
    with pytest.raises(ValueError):
        scenario_probability(low=1, central=2, high=3, threshold=2, samples=99)
