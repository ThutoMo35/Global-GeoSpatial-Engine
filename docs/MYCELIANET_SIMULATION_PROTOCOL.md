# MyceliaNet known-vs-unseen simulation protocol

**Status:** evaluation harness added; synthetic Monte Carlo only has been executed outside GGE CI. No real observation file was available in the repository or working session, so no real-data performance result is claimed.

## What this harness tests

`scripts/mycelianet_monte_carlo.py` implements a transparent robust-distance OOD baseline. It is **not** MyceliaNet, not a trained neural network and not an authenticity detector. It asks whether feature vectors resemble a training distribution sufficiently to remain inside a calibrated envelope. A flagged sample is an item for review, not an invalid observation.

The Monte Carlo generator contains three separate test populations:
1. Known-distribution real-like samples drawn from the same Gaussian feature distribution as training. These are simulated, not actual observations.
2. Unseen real-like regime samples drawn from a shifted/noisier distribution. These are also simulated; "real-like" describes the scenario design, not a real-world acquisition.
3. A distinct synthetic generator with periodic, exponential-tail and bimodal features.

The harness reports the known false-unknown rate, shifted-regime detection rate and synthetic-pattern detection rate across reproducible random seeds. These rates depend on the chosen distributions and are not estimates of field performance.

## Real data mode

No automatic download or external request occurs. Supply a local CSV with numeric feature columns and invoke:

```bash
python scripts/mycelianet_monte_carlo.py \
  --real-csv /path/to/observations.csv \
  --features temperature dew_point wind_speed pressure \
  --output evaluation-real.json
```

Rows are kept in file order and split chronologically: first 70% fit, next 15% calibration, final 15% test. This is only appropriate if file order is a valid time order. For multi-station data, first group and split by station/site as well; random row splitting can leak station and seasonal signatures. The real-data output is unlabelled novelty screening and cannot report accuracy without independently reviewed labels.

For GGE's initial environmental research, NOAA NCEI's Global Historical Climatology Network-hourly (GHCNh) is the current successor to ISD and provides station observations including temperature, dew point, precipitation, pressure, humidity and wind. NCEI documents global station coverage and quality-control flags, but notes uneven coverage and data-access/cloud-migration delays. Dataset DOI: https://doi.org/10.25921/jp3d-3v19. Product documentation: https://www.ncei.noaa.gov/products/global-historical-climatology-network-hourly.

GHCN-Daily is an alternative for daily maximum/minimum temperature and precipitation. Its documentation describes quality assurance, but also identifies WMO Resolution 40 restrictions that can apply to non-U.S. observations for commercial re-export/use. Do not infer a blanket commercial licence from public download availability. Check station/source-level terms and the intended GGE use before importing. DOI: https://doi.org/10.7289/V5D21VHZ. Documentation: https://www.ncei.noaa.gov/products/land-based-station/global-historical-climatology-network-daily.

## Required extensions before model promotion

- Obtain an immutable, rights-cleared, source-labelled dataset and preserve raw files, checksums, station metadata, quality flags, units, temporal coverage and licence.
- Use a separate calibration period and spatially held-out stations/regions. For time series, use forward-chaining validation and avoid future leakage.
- Compare robust MAD, standardised z-score, Isolation Forest/One-Class SVM where dependencies and model assumptions are justified, and the actual trained MyceliaNet model.
- Add labelled anomaly/OOD cases and report AUROC, AUPRC, false-unknown rate, detection rate, risk-coverage, calibration, confidence intervals and per-station/per-season performance.
- Include benign extremes, missingness, sensor drift, unit mistakes, timestamp errors, duplicated observations, station relocation and genuinely rare weather events.
- Run ablations for FFT diagnostics, recurrent state, tree ensemble, evidential head and memory; do not let FFT diagnostics determine provenance.
- Add Monte Carlo parameter sweeps for noise, feature correlation, missingness, seasonal drift, station shift and class imbalance.
- Preserve flagged observations; never auto-delete, rewrite or mark them synthetic.

## Current experiment result

A deterministic 100-trial Monte Carlo run (500 training rows and 250 rows per test condition per trial, seed base 20261218) using the robust-distance baseline produced:

| Condition | Mean fraction flagged as unknown |
|---|---:|
| Known-distribution simulated observations | 1.188% |
| Shifted, unseen real-like simulated regime | 36.472% |
| Distinct periodic/heavy-tail synthetic generator | 99.980% |

Mean threshold: 3.025 robust-scale units.

Interpretation: the selected synthetic generator is easy for this simple feature-distance baseline to flag, while the shifted real-like regime is detected only partially. This is the desired warning against calling all unseen observations synthetic or automatically rejecting them. Results are conditional on the synthetic distributions and are not real-data validation.

## Evidence boundary

- Monte Carlo simulation is not a real dataset test.
- The real CSV mode is implemented but has not been run because no source-verified real observation file was supplied or available in the repository during this run.
- No MyceliaNet PyTorch forward pass, training, calibration or model comparison has occurred: the model source remains incomplete/unlicensed and no checkpoint exists.
- CI tests validate the evaluation harness and existing GGE code; they do not prove scientific generalisation.
