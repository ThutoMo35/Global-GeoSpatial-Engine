"""Bounded combinatorics and scenario generation; scenarios are not observations."""
from itertools import combinations, permutations, product
from math import comb, isfinite, perm, prod
from numbers import Real
from typing import Sequence


def _guard(n: int, limit: int) -> None:
    if not isinstance(limit, int) or isinstance(limit, bool) or limit < 1 or n > limit:
        raise ValueError(f"Requested search space exceeds configured limit ({limit}).")


def count_permutations(n: int, r: int) -> int:
    if not isinstance(n, int) or not isinstance(r, int) or isinstance(n, bool) or isinstance(r, bool):
        raise ValueError("n and r must be integers.")
    if n < 0 or r < 0 or r > n:
        raise ValueError("Require 0 <= r <= n.")
    return perm(n, r)


def count_combinations(n: int, r: int) -> int:
    if not isinstance(n, int) or not isinstance(r, int) or isinstance(n, bool) or isinstance(r, bool):
        raise ValueError("n and r must be integers.")
    if n < 0 or r < 0 or r > n:
        raise ValueError("Require 0 <= r <= n.")
    return comb(n, r)


def enumerate_permutations(items: Sequence, r: int, *, max_results: int = 1000) -> list[list]:
    total = count_permutations(len(items), r)
    _guard(total, max_results)
    return [list(x) for x in permutations(items, r)]


def enumerate_combinations(items: Sequence, r: int, *, max_results: int = 1000) -> list[list]:
    total = count_combinations(len(items), r)
    _guard(total, max_results)
    return [list(x) for x in combinations(items, r)]


def enumerate_factorial_design(factors: dict[str, Sequence], *, max_runs: int = 1000) -> list[dict]:
    if not factors or any(not levels for levels in factors.values()):
        raise ValueError("Provide at least one factor and one level per factor.")
    if any(not isinstance(name, str) or not name.strip() for name in factors):
        raise ValueError("Factor names must be non-empty strings.")
    names, levels = list(factors), list(factors.values())
    total = prod(len(x) for x in levels)
    _guard(total, max_runs)
    return [dict(zip(names, row, strict=True)) for row in product(*levels)]


def linear_extrapolation(x: Sequence[float], y: Sequence[float], future_x: Sequence[float]) -> dict:
    """Least-squares linear scenario with explicit out-of-range flags; not causal."""
    if len(x) != len(y) or len(x) < 3:
        raise ValueError("At least three paired observations are required.")
    values = [*x, *y, *future_x]
    if any(not isinstance(v, Real) or isinstance(v, bool) or not isfinite(v) for v in values):
        raise ValueError("All values must be finite real numbers.")
    xbar, ybar = sum(x) / len(x), sum(y) / len(y)
    denom = sum((v - xbar) ** 2 for v in x)
    if denom == 0:
        raise ValueError("Predictor values must vary.")
    slope = sum((a - xbar) * (b - ybar) for a, b in zip(x, y, strict=True)) / denom
    intercept = ybar - slope * xbar
    lo, hi = min(x), max(x)
    return {
        "method": "ordinary_least_squares_linear",
        "parameters": {"slope": slope, "intercept": intercept},
        "predictions": [{"x": v, "estimate": intercept + slope * v,
                         "is_extrapolation": v < lo or v > hi} for v in future_x],
        "training_range": [lo, hi],
        "limitations": ["Associational model; not causal.", "No prediction interval calculated.",
                        "Extrapolation assumes the fitted linear relationship persists.",
                        "Input provenance and units must be supplied by the caller."],
        "observed_data_modified": False,
    }
