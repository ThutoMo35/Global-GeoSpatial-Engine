import math

import pytest

from scripts.mycelianet_monte_carlo import (
    RobustOODGate,
    evaluate_real_csv,
    run_monte_carlo,
)


def test_robust_gate_fits_known_data_and_flags_distribution_shift():
    train = [[float(i % 7), float((i * 3) % 11)] for i in range(100)]
    gate = RobustOODGate().fit(train)
    assert len(gate.predict_unknown(train)) == len(train)
    # Prediction validates a minimum batch size of eight rows; exercise that
    # public contract while keeping every shifted sample far outside training.
    shifted = [[1000.0 + i * 100, -1000.0 - i * 100] for i in range(8)]
    assert all(gate.predict_unknown(shifted))


def test_robust_gate_rejects_bad_shapes_and_nonfinite_values():
    with pytest.raises(ValueError):
        RobustOODGate().fit([[1.0], [math.nan]] * 4)
    gate = RobustOODGate().fit([[float(i), float(i * 2)] for i in range(10)])
    with pytest.raises(ValueError):
        gate.predict_unknown([[1.0]])
    with pytest.raises(ValueError):
        gate.predict_unknown([[1.0, math.inf]])


def test_monte_carlo_is_reproducible_and_separates_conditions():
    a = run_monte_carlo(trials=12, train_n=120, test_n=60, seed=42)
    b = run_monte_carlo(trials=12, train_n=120, test_n=60, seed=42)
    assert a == b
    assert a["means"]["unseen_real_detection_rate"] > a["means"]["known_false_unknown_rate"]
    assert a["means"]["synthetic_detection_rate"] > 0.5
    assert "not MyceliaNet inference" in a["role"]


def test_real_csv_uses_chronological_split_and_preserves_flags(tmp_path):
    path = tmp_path / "observations.csv"
    path.write_text(
        "date,temp,wind\n" + "".join(
            f"2020-{i:03d},{20 + i * 0.01},{3 + i * 0.02}\n" for i in range(1, 101)
        ),
        encoding="utf-8",
    )
    result = evaluate_real_csv(path, ["temp", "wind"])
    assert result["fit_rows"] == 70
    assert result["calibration_rows"] == 15
    assert result["test_rows"] == 15
    assert "No real-vs-synthetic label is inferred." in result["limitations"]
