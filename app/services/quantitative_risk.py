"""Historical quantitative risk metrics with explicit return conventions.

Inputs are aligned, decimal simple returns per observation. The module does not
infer dates, frequency, currency, risk-free curves, benchmark selection or data
quality. It is a descriptive calculation library, not an investment signal.
"""
from __future__ import annotations

import math
from statistics import mean, stdev
from typing import Sequence

MAX_OBSERVATIONS = 100_000


def _finite_number(name: str, value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite number")
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{name} must be a finite number")
    return result


def _returns(name: str, values: Sequence[float], minimum: int = 2) -> list[float]:
    if not isinstance(values, (list, tuple)) or not minimum <= len(values) <= MAX_OBSERVATIONS:
        raise ValueError(f"{name} must contain {minimum}..{MAX_OBSERVATIONS} observations")
    result = [_finite_number(f"{name}[{index}]", value) for index, value in enumerate(values)]
    if any(value < -1.0 for value in result):
        raise ValueError(f"{name} contains a simple return below -100%")
    return result


def _periods_per_year(value: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 1_000_000:
        raise ValueError("periods_per_year must be an integer from 1 to 1000000")
    return value


def _confidence(value: float) -> float:
    confidence = _finite_number("confidence", value)
    if not 0.5 <= confidence < 1.0:
        raise ValueError("confidence must be in [0.5, 1)")
    return confidence


def sharpe_ratio(
    returns: Sequence[float],
    risk_free_rate_per_period: float = 0.0,
    periods_per_year: int = 252,
) -> dict:
    """Annualised Sharpe using sample standard deviation of period excess returns."""
    data = _returns("returns", returns)
    risk_free = _finite_number("risk_free_rate_per_period", risk_free_rate_per_period)
    periods = _periods_per_year(periods_per_year)
    excess = [value - risk_free for value in data]
    volatility = stdev(excess)
    if volatility == 0.0:
        raise ValueError("Sharpe ratio is undefined when excess-return volatility is zero")
    ratio = mean(excess) / volatility * math.sqrt(periods)
    if not math.isfinite(ratio):
        raise ValueError("Sharpe calculation exceeded finite numeric range")
    return {
        "sharpe_ratio": ratio,
        "mean_excess_return_per_period": mean(excess),
        "sample_excess_return_volatility_per_period": volatility,
        "periods_per_year": periods,
        "method": "annualised_arithmetic_mean_over_sample_standard_deviation",
        "risk_free_rate_convention": "decimal simple return per observation",
    }


def sortino_ratio(
    returns: Sequence[float],
    target_return_per_period: float = 0.0,
    periods_per_year: int = 252,
) -> dict:
    """Annualised Sortino using downside deviation over all observations."""
    data = _returns("returns", returns)
    target = _finite_number("target_return_per_period", target_return_per_period)
    periods = _periods_per_year(periods_per_year)
    excess = [value - target for value in data]
    downside_deviation = math.sqrt(
        sum(min(value, 0.0) ** 2 for value in excess) / len(excess)
    )
    if downside_deviation == 0.0:
        raise ValueError("Sortino ratio is undefined when downside deviation is zero")
    ratio = mean(excess) / downside_deviation * math.sqrt(periods)
    if not math.isfinite(ratio):
        raise ValueError("Sortino calculation exceeded finite numeric range")
    return {
        "sortino_ratio": ratio,
        "mean_excess_return_per_period": mean(excess),
        "downside_deviation_per_period": downside_deviation,
        "downside_observations": sum(value < 0.0 for value in excess),
        "periods_per_year": periods,
        "method": "annualised_arithmetic_mean_over_full_sample_downside_deviation",
        "target_return_convention": "decimal simple return per observation",
    }


def maximum_drawdown(returns: Sequence[float]) -> dict:
    """Maximum peak-to-trough loss on a wealth index starting at 1.0."""
    data = _returns("returns", returns, minimum=1)
    wealth = 1.0
    peak_wealth = 1.0
    peak_index = -1  # Initial wealth is the peak before observation 0.
    max_drawdown = 0.0
    max_peak_index: int | None = None
    trough_index: int | None = None

    for index, period_return in enumerate(data):
        wealth *= 1.0 + period_return
        if not math.isfinite(wealth):
            raise ValueError("Cumulative wealth index exceeded finite numeric range")
        if wealth > peak_wealth:
            peak_wealth = wealth
            peak_index = index
        drawdown = (peak_wealth - wealth) / peak_wealth
        if drawdown > max_drawdown:
            max_drawdown = drawdown
            max_peak_index = peak_index
            trough_index = index

    return {
        "maximum_drawdown": max_drawdown,
        "maximum_drawdown_percent": max_drawdown * 100.0,
        "peak_index": max_peak_index,
        "trough_index": trough_index,
        "initial_wealth": 1.0,
        "method": "cumulative_simple_return_wealth_index_with_initial_peak",
    }


def _historical_losses(returns: Sequence[float], confidence: float) -> tuple[list[float], float]:
    data = _returns("returns", returns)
    level = _confidence(confidence)
    losses = sorted(-value for value in data)
    position = (len(losses) - 1) * level
    lower = math.floor(position)
    upper = math.ceil(position)
    fraction = position - lower
    quantile = losses[lower] if lower == upper else (
        losses[lower] * (1.0 - fraction) + losses[upper] * fraction
    )
    if not math.isfinite(quantile):
        raise ValueError("Historical quantile exceeded finite numeric range")
    return losses, quantile


def historical_var(returns: Sequence[float], confidence: float = 0.95) -> dict:
    """Empirical historical VaR; positive values denote losses, negative values gains."""
    losses, value = _historical_losses(returns, confidence)
    return {
        "value_at_risk_loss": value,
        "confidence": _confidence(confidence),
        "observations": len(losses),
        "method": "historical_empirical_linear_quantile_of_negative_simple_returns",
        "sign_convention": "positive is a loss; negative is a gain threshold",
    }


def expected_shortfall(returns: Sequence[float], confidence: float = 0.95) -> dict:
    """Empirical ES as the fractional-weight mean of the worst (1-confidence) tail."""
    losses, _ = _historical_losses(returns, confidence)
    level = _confidence(confidence)
    tail_mass = (1.0 - level) * len(losses)
    remaining = tail_mass
    weighted_terms = []
    for loss in reversed(losses):
        weight = min(1.0, remaining)
        weighted_terms.append(loss * (weight / tail_mass))
        remaining -= weight
        if remaining <= 1e-12:
            break
    if tail_mass <= 0.0 or remaining > 1e-9:
        raise ValueError("Unable to construct the empirical tail")
    weighted_loss = math.fsum(weighted_terms)
    result = weighted_loss
    if not math.isfinite(result):
        raise ValueError("Expected-shortfall calculation exceeded finite numeric range")
    return {
        "expected_shortfall_loss": result,
        "confidence": level,
        "tail_observations_equivalent": tail_mass,
        "observations": len(losses),
        "method": "historical_fractional_weighted_mean_of_worst_tail_losses",
        "sign_convention": "positive is a loss; negative is a gain threshold",
    }


def beta(
    asset_returns: Sequence[float],
    benchmark_returns: Sequence[float],
) -> dict:
    """Sample covariance(asset, benchmark) / sample variance(benchmark)."""
    asset = _returns("asset_returns", asset_returns)
    benchmark = _returns("benchmark_returns", benchmark_returns)
    if len(asset) != len(benchmark):
        raise ValueError("asset_returns and benchmark_returns must be aligned and equal length")

    asset_mean = mean(asset)
    benchmark_mean = mean(benchmark)
    benchmark_ss = sum((value - benchmark_mean) ** 2 for value in benchmark)
    if benchmark_ss == 0.0:
        raise ValueError("Beta is undefined when benchmark-return variance is zero")
    covariance_ss = sum(
        (left - asset_mean) * (right - benchmark_mean)
        for left, right in zip(asset, benchmark, strict=True)
    )
    beta_value = covariance_ss / benchmark_ss
    asset_ss = sum((value - asset_mean) ** 2 for value in asset)
    correlation = (
        covariance_ss / math.sqrt(asset_ss * benchmark_ss)
        if asset_ss > 0.0
        else None
    )
    if not math.isfinite(beta_value):
        raise ValueError("Beta calculation exceeded finite numeric range")
    if correlation is not None:
        correlation = max(-1.0, min(1.0, correlation))
    return {
        "beta": beta_value,
        "correlation": correlation,
        "observations": len(asset),
        "method": "sample_covariance_asset_benchmark_over_sample_benchmark_variance",
        "risk_free_adjustment": "none; total simple returns are used",
    }
