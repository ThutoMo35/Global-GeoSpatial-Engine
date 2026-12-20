# Spatial-temporal evaluation foundation

**Status:** deterministic split utility implemented; no model has been trained or scored.

## Why this exists

Random splits can underestimate prediction error when observations are spatially or temporally dependent. GGE therefore needs evaluation partitions that match the intended deployment question. Roberts et al. (2017) discuss spatial, temporal and hierarchical dependence; Valavi et al. (2019) describe spatial/environmental blocks, buffers and fold diagnostics.

## Implemented contract

`app.core.spatiotemporal_validation.make_spatiotemporal_holdout` creates a deterministic, auditable partition:

- **Test:** observations in one stable hash-assigned spatial grid fold at or after a forward temporal cutoff.
- **Train:** observations in other folds, earlier than the cutoff minus a configurable temporal gap, and outside the configured spatial buffer around held-out grid cells.
- **Excluded:** all other observations, including earlier samples in held-out blocks, future samples outside the held-out fold, and samples in temporal/spatial buffer zones.

The return value contains sorted sample IDs for train, test and excluded partitions plus the CRS, block size, fold, cutoff and gap configuration. The function does not mutate records, fit models, download data or compute scores.

## Coordinate and time safeguards

- Inputs `x_m` and `y_m` must be coordinates in a projected CRS with metre axes. Geographic longitude/latitude is rejected.
- Choose a locally appropriate projected CRS for the study area. For Botswana's Kanye/Gaborone work, EPSG:32735 may be suitable within its area of use; do not apply it globally.
- Timestamps must be timezone-aware ISO-8601 values or aware Python datetimes.
- The spatial grid uses deterministic SHA-256 assignment, not Python's process-randomized `hash()`.
- A buffer of one block excludes the eight surrounding grid cells around every held-out block (Chebyshev neighbourhood). It is conservative and can substantially reduce training data.
- Block size and buffer distance must be justified from the prediction domain, sampling design and residual/covariate autocorrelation. They are not inferred automatically.

## Not yet implemented

This is a split primitive, not a complete evaluation framework. Still required: fold-balance and coverage diagnostics, repeated spatial partitions, environmental novelty checks, task-specific baselines and metrics, confidence intervals, probability calibration, uncertainty/abstention, drift tests, dataset/model cards and independent Botswana/SADC benchmark data.

Do not report model skill or operational readiness from this utility alone.

## Research

- Roberts, D. R., et al. (2017). Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. *Ecography*, 40, 913–929. https://doi.org/10.1111/ecog.02881
- Valavi, R., et al. (2019). blockCV: An R package for generating spatially or environmentally separated folds for k-fold cross-validation of species distribution models. *Methods in Ecology and Evolution*, 10(2), 225–232. https://doi.org/10.1111/2041-210X.13107

The R package blockCV is GPL-3.0-or-later; this GGE implementation does not copy its code and has no new runtime dependency beyond GGE's existing pyproj requirement.
