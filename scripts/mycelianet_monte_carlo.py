"""Reproducible known-vs-unseen evaluation harness for MyceliaNet research.

This evaluates a transparent robust-distance abstention baseline, NOT the
unavailable MyceliaNet neural network. Real CSV mode is opt-in and never
downloads data. Synthetic Monte Carlo mode is deterministic by seed.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import random
from pathlib import Path
from statistics import median
from typing import Sequence


def _quantile(values: Sequence[float], q: float) -> float:
    ordered = sorted(values)
    if not ordered:
        raise ValueError("quantile requires values")
    pos = (len(ordered) - 1) * q
    lo = math.floor(pos)
    hi = math.ceil(pos)
    return ordered[lo] + (ordered[hi] - ordered[lo]) * (pos - lo)


def _validate_matrix(rows: Sequence[Sequence[float]]) -> tuple[int, int]:
    if len(rows) < 8:
        raise ValueError("at least eight rows are required")
    width = len(rows[0])
    if width < 1 or any(len(row) != width for row in rows):
        raise ValueError("matrix must be rectangular and non-empty")
    if any(not math.isfinite(float(v)) for row in rows for v in row):
        raise ValueError("all features must be finite")
    return len(rows), width


class RobustOODGate:
    """Feature-wise robust-distance gate calibrated only on the training split."""

    def __init__(self, calibration_quantile: float = 0.99):
        if not 0.5 < calibration_quantile < 1:
            raise ValueError("calibration_quantile must be in (0.5, 1)")
        self.q = calibration_quantile
        self.center: list[float] = []
        self.scale: list[float] = []
        self.threshold = 0.0

    def _scores(self, rows: Sequence[Sequence[float]]) -> list[float]:
        return [
            max(abs(float(v) - c) / s for v, c, s in zip(row, self.center, self.scale, strict=True))
            for row in rows
        ]

    def fit(self, rows: Sequence[Sequence[float]]) -> "RobustOODGate":
        _, width = _validate_matrix(rows)
        self.center = [median([float(row[j]) for row in rows]) for j in range(width)]
        scales = []
        for j in range(width):
            values = [float(row[j]) for row in rows]
            mad = median([abs(v - self.center[j]) for v in values])
            # A tiny scale floor prevents division by zero but is not a learned variance.
            scales.append(max(1.4826 * mad, 1e-9))
        self.scale = scales
        self.threshold = _quantile(self._scores(rows), self.q)
        return self

    def predict_unknown(self, rows: Sequence[Sequence[float]]) -> list[bool]:
        _validate_matrix(rows)
        if not self.center:
            raise RuntimeError("fit must be called before prediction")
        if any(len(row) != len(self.center) for row in rows):
            raise ValueError("feature width differs from training schema")
        return [score > self.threshold for score in self._scores(rows)]


def _normal_rows(rng: random.Random, count: int, means: Sequence[float],
                 stds: Sequence[float]) -> list[list[float]]:
    return [[rng.gauss(mu, sigma) for mu, sigma in zip(means, stds, strict=True)]
            for _ in range(count)]


def run_monte_carlo(*, trials: int = 100, train_n: int = 500,
                    test_n: int = 250, seed: int = 20261218) -> dict:
    if trials < 1 or train_n < 30 or test_n < 10:
        raise ValueError("trials>=1, train_n>=30 and test_n>=10 required")
    rows = []
    for trial in range(trials):
        rng = random.Random(seed + trial)
        train = _normal_rows(rng, train_n, [0, 0, 0, 0], [1, 1, 1, 1])
        known = _normal_rows(rng, test_n, [0, 0, 0, 0], [1, 1, 1, 1])
        # Unseen real-like regime: correlated seasonal/region shift, not synthetic truth.
        shifted = _normal_rows(rng, test_n, [1.8, 1.5, 0.0, -1.7], [1.15, 1.2, 1, 1.3])
        # Distinct synthetic generator family: periodic and heavy-tailed artefacts.
        synthetic = []
        for i in range(test_n):
            phase = i * 0.37
            synthetic.append([
                2.4 * math.sin(phase) + rng.gauss(0, 0.12),
                2.0 * math.cos(phase * 0.7) + rng.gauss(0, 0.15),
                (rng.expovariate(0.7) - 1.0) * 1.8,
                rng.choice([-4.0, 4.0]) + rng.gauss(0, 0.2),
            ])
        gate = RobustOODGate().fit(train)
        pred_known = gate.predict_unknown(known)
        pred_shifted = gate.predict_unknown(shifted)
        pred_synth = gate.predict_unknown(synthetic)
        rows.append({
            "known_false_unknown_rate": sum(pred_known) / test_n,
            "unseen_real_detection_rate": sum(pred_shifted) / test_n,
            "synthetic_detection_rate": sum(pred_synth) / test_n,
            "threshold": gate.threshold,
        })
    def mean(key: str) -> float:
        return sum(row[key] for row in rows) / len(rows)
    return {
        "method": "robust_mad_max_feature_distance",
        "role": "OOD baseline only; not MyceliaNet inference",
        "seed": seed, "trials": trials, "train_n_per_trial": train_n,
        "test_n_per_condition_per_trial": test_n,
        "means": {
            key: mean(key) for key in (
                "known_false_unknown_rate",
                "unseen_real_detection_rate",
                "synthetic_detection_rate",
            )
        },
        "threshold_mean": mean("threshold"),
        "limitations": [
            "All Monte Carlo samples are simulated, not observed measurements.",
            "OOD detection is not semantic novelty or synthetic-content authentication.",
            "Threshold is calibrated on training rows; use a separate calibration split in model studies.",
            "This baseline is not the MyceliaNet neural network.",
        ],
    }


def load_real_csv(path: Path, features: list[str]) -> tuple[list[list[float]], dict]:
    """Load caller-provided observations; rows are kept in file order for temporal split."""
    with path.open(newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        if not reader.fieldnames or any(name not in reader.fieldnames for name in features):
            raise ValueError("CSV must contain every requested feature column")
        rows = []
        for line_no, row in enumerate(reader, start=2):
            try:
                values = [float(row[name]) for name in features]
            except (TypeError, ValueError) as exc:
                raise ValueError(f"invalid numeric value on CSV line {line_no}") from exc
            if any(not math.isfinite(v) for v in values):
                raise ValueError(f"non-finite value on CSV line {line_no}")
            rows.append(values)
    _validate_matrix(rows)
    return rows, {
        "path": str(path), "features": features, "rows": len(rows),
        "split": "chronological; first 70% fit, next 15% calibrate, final 15% test",
        "source_status": "caller_supplied; verify source, licence, station, flags and units separately",
    }


def evaluate_real_csv(path: Path, features: list[str]) -> dict:
    rows, metadata = load_real_csv(path, features)
    n = len(rows)
    fit_end, cal_end = int(n * 0.70), int(n * 0.85)
    fit, calibration, test = rows[:fit_end], rows[fit_end:cal_end], rows[cal_end:]
    if min(len(fit), len(calibration), len(test)) < 8:
        raise ValueError("dataset too small for chronological 70/15/15 split")
    gate = RobustOODGate().fit(fit)
    # Calibrate threshold on the middle time block, not on the fit block.
    scores = gate._scores(calibration)
    gate.threshold = _quantile(scores, 0.99)
    flags = gate.predict_unknown(test)
    return {
        "method": "robust_mad_max_feature_distance",
        "role": "unlabelled novelty screening; no accuracy claim without reviewed labels",
        "metadata": metadata,
        "fit_rows": len(fit), "calibration_rows": len(calibration), "test_rows": len(test),
        "flagged_test_rows": sum(flags), "test_flag_rate": sum(flags) / len(flags),
        "calibration_threshold": gate.threshold,
        "limitations": [
            "A flagged observation may be a valid extreme weather event or sensor regime.",
            "No real-vs-synthetic label is inferred.",
            "No ground-truth anomaly labels are available in this protocol.",
            "Do not discard or overwrite flagged observations.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--monte-carlo", action="store_true")
    parser.add_argument("--trials", type=int, default=100)
    parser.add_argument("--real-csv", type=Path)
    parser.add_argument("--features", nargs="+")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.real_csv:
        if not args.features:
            parser.error("--features is required with --real-csv")
        result = evaluate_real_csv(args.real_csv, args.features)
    else:
        result = run_monte_carlo(trials=args.trials)
    rendered = json.dumps(result, indent=2, sort_keys=True)
    if args.output:
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)


if __name__ == "__main__":
    main()
