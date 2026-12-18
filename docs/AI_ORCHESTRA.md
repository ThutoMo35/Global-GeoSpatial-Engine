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


## Model watchlist and admission gates — 2026-12-16

### GeoCore-9B (research watchlist; not approved for deployment)

- Provider: KAIST VICLab; NeurIPS 2026; 9.24B-parameter Flow-Matching Diffusion Transformer.
- Weights: Apache-2.0 according to the model repository; BF16 sharded safetensors. Raw parameter storage is approximately 18.5 GB before VAE, activations, runtime and batching overhead. No GGE hardware benchmark has been performed.
- Input scope: 256x256 RGB optical Earth-observation imagery, conditioned by text, ground-sample distance, latitude and longitude. The published model card says global training coverage is uneven by region.
- Training corpus: Git-10M under CC BY-NC-ND 4.0. The model card says (re)training on that corpus is restricted to non-commercial use. The distinction between Apache-licensed released weights and the dataset's downstream implications for commercial inference/adaptation requires legal review; do not infer commercial clearance from the weights licence alone.
- Candidate research tasks: controlled synthetic-data augmentation and experimental cloud-removal or SAR-to-optical adaptation. Synthetic output is never a real observation, ground truth, evidence of site conditions, or a substitute for independently sourced imagery.
- Admission: watchlist only; weights not downloaded, checksum not verified, inference not run, spatial/temporal evaluation not performed, calibration not assessed and commercial use not cleared.

### Registry requirements

The documentation watchlist is not yet a runtime model registry. Before a model can be admitted, record separate code/weight/training-data licences, source URL, immutable revision, checksum, model card, dataset lineage, modality/resolution/CRS assumptions, geographic and temporal coverage, hardware requirements, benchmark owner, spatial/temporal blocked validation, calibration, uncertainty, subgroup/regional performance, drift thresholds, human approval and rollback target. Unknown or incompatible licence fields must fail closed. A model adapter being loadable does not make its outputs operationally trusted.


## Experimental candidate: MyceliaNet (not runtime integrated)

MyceliaNet is listed in the static model catalogue as a source-only, unvalidated research prototype. It is not an installed adapter and has no trained weights or licensed training set. Its outputs (class probabilities, Dirichlet evidence/uncertainty, abstention and state) do not match this orchestra's scalar `ModelSignal` contract. Do not coerce it into a scalar signal without a validated task-specific mapping, calibration and preserved structured provenance. FFT-derived features are diagnostics only and cannot authorize source authenticity or verified-memory writes. Full technical review: [MYCELIANET_RESEARCH_REVIEW.md](MYCELIANET_RESEARCH_REVIEW.md).
