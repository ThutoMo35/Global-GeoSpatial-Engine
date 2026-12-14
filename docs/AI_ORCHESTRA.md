# GGE AI Orchestra

Copyright © 2026 ACM Studios Botswana. All Rights Reserved.

## Model families
- Multilayer perceptrons trained by backpropagation for tabular scoring.
- CNNs for raster imagery and remote sensing.
- Temporal networks (LSTM/GRU/temporal convolution/transformers) for time series.
- Graph neural networks for spatial and infrastructure relationships.
- Random forests and gradient-boosted trees for tabular baselines.
- Isolation Forest and other anomaly detectors for outlier screening.
- Bounded decision-tree lookahead for scenario exploration.

Backpropagation is a training method, not a separate model family. Every model needs versioned data lineage, licence, configuration, spatial/temporal holdout evaluation, calibration, uncertainty, drift monitoring, an owner and rollback target. Prevent leakage between nearby pixels, sites, dates and entities.

## Ensemble and authority
The coordinator combines independent model signals and returns a risk score and review recommendation. Models never grant access, change permissions, execute code, delete data or publish results. A missing model, exception, invalid score or empty ensemble triggers a conservative hold/review result. Decision-tree planning is bounded and sandboxed.

## Status
The repository contains a pluggable coordinator and adapter contracts. It does not include trained production neural networks, random forests, weights, datasets, GPU serving or validated domain performance. Those require approved training pipelines and independent evaluation.
