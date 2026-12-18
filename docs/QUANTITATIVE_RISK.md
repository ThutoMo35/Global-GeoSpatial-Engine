# Quantitative risk metrics

**Status:** executable historical statistics; not an investment signal, forecast, suitability assessment or trading instruction.

GGE exposes six descriptive risk metrics through the existing allowlisted algorithm API:

- `POST /api/v1/research/algorithms/execute`
- `GET /api/v1/research/algorithms?domain=quantitative_risk`

The registry identifiers are `GGE-RISK-001` through `GGE-RISK-006`. The scientific-core catalogue links each identifier to its implementation and a named regression test. No arbitrary expression or user-supplied code is executed by these methods.

## Input contract

All return observations are **decimal simple returns** in chronological order (for example, 1% is `0.01`, not `1`). Series must be finite, contain no simple return below -100%, and contain no more than 100,000 observations. The engine does not silently drop missing values, align timestamps, infer sampling frequency, adjust for cash flows, fees, taxes, currency or corporate actions. The caller must prepare and document an aligned, comparable sample.

Annualised ratios require an explicit `periods_per_year` assumption (default 252). Risk-free and target returns are decimal returns **per observation**, not annual rates. Convert them to the observation frequency before calling.

## Methods and conventions

| ID | Metric | Calculation convention |
|---|---|---|
| GGE-RISK-001 | Sharpe ratio | Arithmetic mean of period excess returns divided by sample standard deviation, multiplied by √(periods per year). |
| GGE-RISK-002 | Sortino ratio | Arithmetic mean of all period excess returns (return minus target) divided by downside deviation, multiplied by √(periods per year). Downside deviation is the root mean square of negative target shortfalls across all observations. |
| GGE-RISK-003 | Maximum drawdown | Largest peak-to-trough percentage decline in a cumulative wealth index starting at 1.0; the initial wealth is a valid peak. |
| GGE-RISK-004 | Historical VaR | Linear empirical quantile at the requested confidence of negative simple returns. Positive values denote losses; negative values denote a gain threshold. |
| GGE-RISK-005 | Historical expected shortfall | Fractional-weighted average of the worst (1-confidence) fraction of empirical losses. Fractional tail weights avoid rounding a small sample to a whole number of observations. |
| GGE-RISK-006 | Beta | Sample covariance of asset and benchmark simple returns divided by sample variance of benchmark returns. No risk-free adjustment is applied. |

### Interpretation cautions

- Sharpe and Sortino annualisation assumes the supplied periodic observations and scaling convention are appropriate. Serial correlation, non-stationarity and irregular sampling can make the square-root-of-time convention misleading.
- Sortino is undefined when downside deviation is zero. Sharpe is undefined when excess-return volatility is zero.
- Maximum drawdown depends on observation order and the selected sample window. It is not a maximum possible loss.
- Historical VaR and expected shortfall describe the supplied sample. They do not guarantee a future loss bound; results are sensitive to window selection, tail observations, regime changes and data quality.
- Beta is benchmark-relative historical co-movement, not causality or a stable property. The benchmark must be economically and temporally appropriate.
- No metric includes leverage, liquidity, counterparty, model, operational or geospatial hazard risk unless those effects are represented in the input series.

## Reproducibility and governance

Record the source identifiers, retrieval times, licence/rights evidence, currency, frequency, sample window, missing-data policy, benchmark definition, target/risk-free rate source and all input transformations alongside the existing GGE reproducibility manifest. Keep the original observations immutable. Do not present a result as validated unless the input lineage, assumptions and independent checks have been reviewed.

## Example

```json
{
  "algorithm_id": "GGE-RISK-001",
  "parameters": {
    "returns": [0.01, 0.02, -0.01, 0.03, 0.0],
    "risk_free_rate_per_period": 0.001,
    "periods_per_year": 1
  }
}
```

The example uses a one-observation-per-year annualisation factor only to make the arithmetic transparent. Production analyses must supply a frequency that matches the observations and a risk-free rate at the same frequency.

## Implementation boundary

The current module uses Python's standard library and is deterministic for a fixed input series. It does not fetch market data, connect to brokerage accounts, place orders, optimise a portfolio or make investment recommendations. Any future rolling, conditional, parametric, Monte Carlo, EVT or stress-testing methods require separate registry entries, assumptions, validation datasets and tests.
