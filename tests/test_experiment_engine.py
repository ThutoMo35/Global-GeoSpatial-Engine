import math
import pytest
from app.services.experiment_engine import (
    count_permutations, count_combinations, enumerate_permutations,
    enumerate_combinations, enumerate_factorial_design, linear_extrapolation,
)


def test_permutation_and_combination_counts():
    assert count_permutations(5, 2) == 20
    assert count_combinations(5, 2) == 10


def test_bounded_enumeration():
    assert len(enumerate_permutations([1, 2, 3], 2)) == 6
    assert len(enumerate_combinations([1, 2, 3], 2)) == 3
    with pytest.raises(ValueError):
        enumerate_permutations(range(10), 5, max_results=100)


def test_factorial_design_and_limit():
    assert len(enumerate_factorial_design({"a": [0, 1], "b": ["x", "y"]})) == 4
    with pytest.raises(ValueError):
        enumerate_factorial_design({"a": list(range(20))}, max_runs=10)


def test_linear_extrapolation_labels_outside_training_range():
    result = linear_extrapolation([1, 2, 3], [2, 4, 6], [2, 4])
    assert result["predictions"][0]["estimate"] == pytest.approx(4)
    assert result["predictions"][1]["is_extrapolation"] is True
    assert result["observed_data_modified"] is False


@pytest.mark.parametrize("bad", [math.nan, math.inf, -math.inf, True])
def test_extrapolation_rejects_non_finite_or_boolean_values(bad):
    with pytest.raises(ValueError):
        linear_extrapolation([1, 2, 3], [2, 4, 6], [bad])


def test_integer_parameters_reject_booleans():
    with pytest.raises(ValueError):
        count_combinations(True, 1)
