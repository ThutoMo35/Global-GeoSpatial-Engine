import math
from statistics import mean, stdev

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.executable_science import execute_algorithm, list_algorithms
from app.services.quantitative_risk import (
    beta,
    expected_shortfall,
    historical_var,
    maximum_drawdown,
    sharpe_ratio,
    sortino_ratio,
)


def test_sharpe_uses_period_excess_returns_and_sample_volatility():
    returns = [0.01, 0.02, -0.01, 0.03, 0.0]
    risk_free = 0.001
    excess = [value - risk_free for value in returns]
    result = sharpe_ratio(returns, risk_free_rate_per_period=risk_free, periods_per_year=1)
    assert result["sharpe_ratio"] == pytest.approx(mean(excess) / stdev(excess))
    assert result["periods_per_year"] == 1


def test_sortino_downside_deviation_uses_all_observations():
    result = sortino_ratio([-0.02, 0.01, -0.01, 0.03], periods_per_year=1)
    expected_downside = math.sqrt((0.02**2 + 0.01**2) / 4)
    assert result["downside_deviation_per_period"] == pytest.approx(expected_downside)
    assert result["sortino_ratio"] == pytest.approx(0.0025 / expected_downside)
    assert result["downside_observations"] == 2


def test_maximum_drawdown_includes_initial_wealth_peak():
    result = maximum_drawdown([0.10, -0.20, 0.10, -0.10])
    assert result["maximum_drawdown"] == pytest.approx(0.208)
    assert result["peak_index"] == 0
    assert result["trough_index"] == 3


def test_maximum_drawdown_is_zero_for_monotonic_growth():
    result = maximum_drawdown([0.01, 0.02, 0.03])
    assert result["maximum_drawdown"] == 0.0
    assert result["trough_index"] is None


def test_historical_var_uses_linear_empirical_quantile():
    result = historical_var([-0.01, 0.02, -0.03, 0.04, -0.02], confidence=0.8)
    assert result["value_at_risk_loss"] == pytest.approx(0.022)
    assert result["method"] == "historical_empirical_linear_quantile_of_negative_simple_returns"


def test_expected_shortfall_uses_fractional_tail_weight():
    result = expected_shortfall(
        [-0.01, 0.02, -0.03, 0.04, -0.02],
        confidence=0.7,
    )
    assert result["tail_observations_equivalent"] == pytest.approx(1.5)
    assert result["expected_shortfall_loss"] == pytest.approx((0.03 + 0.5 * 0.02) / 1.5)


def test_expected_shortfall_is_not_below_var_for_same_sample():
    returns = [-0.01, 0.02, -0.03, 0.04, -0.02]
    var = historical_var(returns, confidence=0.8)["value_at_risk_loss"]
    es = expected_shortfall(returns, confidence=0.8)["expected_shortfall_loss"]
    assert es >= var


def test_beta_known_linear_relationship():
    benchmark = [-0.02, -0.01, 0.0, 0.01, 0.02]
    asset = [2.0 * value + 0.003 for value in benchmark]
    result = beta(asset, benchmark)
    assert result["beta"] == pytest.approx(2.0)
    assert result["correlation"] == pytest.approx(1.0)


def test_risk_metrics_are_registered_and_executable():
    catalogue = list_algorithms("quantitative_risk")
    assert catalogue["total"] == 6
    assert {item["id"] for item in catalogue["items"]} == {
        "GGE-RISK-001",
        "GGE-RISK-002",
        "GGE-RISK-003",
        "GGE-RISK-004",
        "GGE-RISK-005",
        "GGE-RISK-006",
    }
    result = execute_algorithm(
        "GGE-RISK-003",
        {"returns": [0.10, -0.20, 0.10, -0.10]},
    )
    assert result["execution"] == "completed"
    assert result["result"]["maximum_drawdown"] == pytest.approx(0.208)


def test_research_api_executes_registered_sharpe_metric():
    response = TestClient(app).post(
        "/api/v1/research/algorithms/execute",
        json={
            "algorithm_id": "GGE-RISK-001",
            "parameters": {
                "returns": [0.01, 0.02, -0.01, 0.03, 0.0],
                "periods_per_year": 1,
            },
        },
    )
    assert response.status_code == 200, response.text
    assert response.json()["algorithm"]["domain"] == "quantitative_risk"


@pytest.mark.parametrize(
    "call",
    [
        lambda: sharpe_ratio([0.01, 0.01], periods_per_year=252),
        lambda: sortino_ratio([0.01, 0.02]),
        lambda: maximum_drawdown([0.01, -1.01]),
        lambda: historical_var([-0.01, 0.02], confidence=1.0),
        lambda: beta([0.01, 0.02], [0.01]),
        lambda: beta([0.01, 0.02], [0.01, 0.01]),
        lambda: sharpe_ratio([0.01, True]),
    ],
)
def test_risk_metrics_reject_undefined_or_invalid_inputs(call):
    with pytest.raises(ValueError):
        call()


def test_scientific_core_registry_links_risk_methods_to_code_and_tests():
    from app.services.scientific_core import method_registry

    methods = {
        item["id"]: item
        for item in method_registry()["methods"]
        if item["id"].startswith("GGE-RISK-")
    }
    assert len(methods) == 6
    for identifier, item in methods.items():
        assert item["algorithm_id"] == identifier
        assert item["implementation"].startswith("app.services.quantitative_risk.")
        assert item["test"].startswith("tests/test_quantitative_risk.py::")


@pytest.mark.parametrize(
    "algorithm_id,parameters,result_key",
    [
        ("GGE-RISK-001", {"returns": [0.01, 0.02, -0.01], "periods_per_year": 1}, "sharpe_ratio"),
        ("GGE-RISK-002", {"returns": [-0.01, 0.02, -0.01], "periods_per_year": 1}, "sortino_ratio"),
        ("GGE-RISK-003", {"returns": [0.10, -0.20]}, "maximum_drawdown"),
        ("GGE-RISK-004", {"returns": [-0.01, 0.02, -0.03], "confidence": 0.8}, "value_at_risk_loss"),
        ("GGE-RISK-005", {"returns": [-0.01, 0.02, -0.03], "confidence": 0.8}, "expected_shortfall_loss"),
        ("GGE-RISK-006", {"asset_returns": [0.02, 0.04, 0.06], "benchmark_returns": [0.01, 0.02, 0.03]}, "beta"),
    ],
)
def test_all_risk_registry_entries_dispatch_to_their_implementations(
    algorithm_id, parameters, result_key
):
    result = execute_algorithm(algorithm_id, parameters)
    assert result["execution"] == "completed"
    assert result_key in result["result"]


def test_expected_shortfall_avoids_intermediate_sum_overflow():
    result = expected_shortfall(
        [1e308, 1e308, 1e308, 1e308],
        confidence=0.5,
    )
    assert math.isfinite(result["expected_shortfall_loss"])
    assert result["expected_shortfall_loss"] == pytest.approx(-1e308)
