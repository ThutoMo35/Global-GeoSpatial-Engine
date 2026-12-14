"""Bounded combinatorics and scenario generation; never label scenarios as observations."""
from itertools import combinations, permutations, product
from math import comb, perm, prod
from typing import Iterable, Sequence


def _guard(n: int, limit: int) -> None:
    if limit < 1 or n > limit:
        raise ValueError(f"Requested search space exceeds configured limit ({limit}).")


def count_permutations(n: int, r: int) -> int:
    if n < 0 or r < 0 or r > n:
        raise ValueError("Require 0 <= r <= n.")
    return perm(n, r)


def count_combinations(n: int, r: int) -> int:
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
    names, levels = list(factors), list(factors.values())
    total = prod(len(x) for x in levels)
    _guard(total, max_runs)
    return [dict(zip(names, row)) for row in product(*levels)]


def linear_extrapolation(x: Sequence[float], y: Sequence[float], future_x: Sequence[float]) -> dict:
    """Least-squares linear extrapolation with explicit range warning; not causal."""
    if len(x) != len(y) or len(x) < 3:
        raise ValueError("At least three paired observations are required.")
    if any(not isinstance(v, (int, float)) for v in [*x, *y, *future_x]):
        raise ValueError("All values must be numeric.")
    xbar, ybar = sum(x)/len(x), sum(y)/len(y)
    denom = sum((v-xbar)**2 for v in x)
    if denom == 0:
        raise ValueError("Predictor values must vary.")
    slope = sum((a-xbar)*(b-ybar) for a, b in zip(x, y))/denom
    intercept = ybar-slope*xbar
    lo, hi = min(x), max(x)
    return {
        "method": "ordinary_least_squares_linear",
        "parameters": {"slope": slope, "intercept": intercept},
        "predictions": [{"x": v, "estimate": intercept+slope*v,
                         "is_extrapolation": v < lo or v > hi} for v in future_x],
        "training_range": [lo, hi],
        "limitations": ["Associational model; not causal.",
                        "No prediction interval calculated.",
                        "Extrapolation assumes the fitted linear relationship persists.",
                        "Input provenance and units must be supplied by the caller."],
        "observed_data_modified": False,
    }
