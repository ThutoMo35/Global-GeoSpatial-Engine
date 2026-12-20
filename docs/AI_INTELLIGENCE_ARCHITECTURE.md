# GGE AI and Machine Learning Intelligence Architecture

Copyright © 2026 ACM Studios Botswana. All Rights Reserved.

## Purpose

GGE uses a model-agnostic, evidence-grounded intelligence architecture. It does not activate every algorithm indiscriminately. Each method is registered against a task, data requirements, assumptions, evaluation protocol, compute budget, uncertainty output and human-approval policy. Deterministic geospatial calculations remain authoritative for geometry, coordinate transformations, units and safety constraints.

## Intelligence layers

1. **Data and evidence:** provenance, schema/physical validation, missingness, outlier flags, deduplication, spatial-temporal consistency, quality and uncertainty.
2. **Representation:** feature stores, geospatial embeddings, raster patches, graph representations, time-series windows and domain ontologies.
3. **Learning:** supervised, unsupervised, semi-supervised, self-supervised, transfer, active, online and federated learning where justified.
4. **Inference:** calibrated prediction, classification, segmentation, detection, clustering, anomaly detection, ranking, retrieval and probabilistic forecasting.
5. **Reasoning and planning:** Bayesian networks, causal graphs, constraint solvers, knowledge graphs, symbolic rules, multi-objective optimisation, scenario analysis and bounded planning.
6. **Orchestration:** specialist agents, tool selection, workflow DAGs, event-driven coordination, retries, idempotency and resource budgets.
7. **Independent verification:** holdout tests, temporal/spatial cross-validation, leakage checks, baselines, calibration, drift, robustness, reproducibility and signed model/data lineage.
8. **Human governance:** explainability, approval gates, rollback, model cards, audit logs and restricted actions.

## Method registry

- Classical statistics: descriptive inference, confidence intervals, hypothesis tests, non-parametric tests, multiple-comparison correction, effect sizes, power analysis, reliability analysis and Cronbach alpha only for appropriate multi-item scales.
- Supervised ML: linear/generalised linear models, regularisation, random forests, gradient boosting, support-vector machines, nearest neighbours and calibrated classifiers.
- Deep learning: MLPs, CNNs, U-Net/segmentation, transformers, temporal convolution, recurrent networks and graph neural networks.
- Geospatial/time-series: spatial regression, geographically weighted methods, kriging/variograms, Gaussian processes, Moran's I, Getis-Ord, Ripley's K, change-point detection, state-space models and spatiotemporal forecasting.
- Unsupervised: k-means, density clustering, hierarchical clustering, PCA, robust PCA, autoencoders and anomaly detection.
- Bayesian/probabilistic: Bayesian inference, hierarchical models, Monte Carlo, Markov chains, hidden Markov models and uncertainty propagation.
- Causal and decision science: causal DAGs, matching, difference-in-differences, synthetic controls, counterfactual analysis, multi-criteria decision analysis and robust optimisation. Correlation and predictive accuracy do not establish causation.
- Reinforcement learning: simulation-first policy research only; no direct control of vehicles, machinery or safety-critical infrastructure.
- Language and knowledge: RAG, hybrid search, reranking, entity resolution, knowledge graphs, ontology mapping and constrained LLM tool use.
- Computer vision/remote sensing: classification, object detection, segmentation, change detection, foundation-model embeddings and multimodal fusion.

## Candidate model registry

The initial machine-readable candidate catalogue is catalog/models.json, with licence and evidence notes in docs/MODEL_REGISTRY.md. It currently records Aurora 1.5, Prithvi-EO-2.0-600M-TL, TerraMind 1.0 tiny and GeoCore-9B. All remain research-watchlist entries; GGE has not downloaded or benchmarked their weights.

Release distinctions matter: Microsoft Aurora repository v2.0.1 is a code/checkpoint-path release, while the documented model is Aurora 1.5. Aurora 1.5 adds 26 surface variables, 36 static variables, hourly lead-time support and a stochastic ensemble variant at 0.25 degrees. Microsoft asks commercial applicants to contact it despite MIT metadata on the code and model repository.

Prithvi-EO-2.0-600M-TL is an Apache-2.0 600M model trained on 4.2 million HLS V2 30 m samples using six multispectral bands. Its time/location-aware input contract must be preserved during sensor harmonisation.

TerraMind 1.0 tiny is an Apache-2.0 model-card candidate with an approximately 212 MB checkpoint and multimodal optical/SAR/DEM/NDVI/land-cover workflows. Its TerraMesh pretraining dataset is CC-BY-SA-4.0 and includes source assets with separate terms, including rights-reserved Copernicus WorldDEM. The tiny size is not proof of Android/ARM suitability; no GGE inference or hardware benchmark has been run. See the TerraMind entry and legal/evaluation gates in `catalog/models.json` and `docs/MODEL_REGISTRY.md`.

GeoCore-9B is a 9.24B optical-image generator. Its weights and code are Apache-2.0, but Git-10M training data are CC BY-NC-ND 4.0 and DINOv3-Sat teacher terms are separate. The upstream reference reports more than approximately 41 GB parameter memory before activation memory for its single-device inference path. Keep it out of operational workflows until rights, hardware, provenance and regional bias are reviewed.

## Model lifecycle

Every model must declare: task, owner, intended geography/population, training data versions and licences, label provenance, feature definitions, CRS/resolution/time window, split strategy, baselines, metrics, confidence calibration, subgroup performance, known failure modes, compute footprint, model licence, inference interface and rollback version.

Use spatial blocks and temporal holdouts where random splits would leak nearby or future information. Keep a final untouched test set. Compare against simple baselines. Evaluate calibration and uncertainty, not only accuracy. Monitor covariate/concept drift and data freshness. Retraining is a candidate until independently evaluated and approved.

## Runtime and extensibility

Use a plugin contract with capability discovery, health checks, version pinning, resource budgets, typed inputs/outputs, provenance and permission scopes. Keep CPU-only baseline paths; GPU acceleration is optional. Support ONNX Runtime for portable inference, PyTorch for training/research, scikit-learn for classical ML, XGBoost/LightGBM where licence and deployment are approved, and geospatial libraries such as GeoPandas, Rasterio, GDAL, xarray and PyProj.

## Safety and scientific integrity

- Never fabricate or silently impute measured observations.
- Label observed, derived, estimated, modelled and synthetic data separately.
- No model output overrides CRS/unit checks, hard legal constraints, access controls or fail-safe rules.
- Sensitive biodiversity locations and personal data require access controls and aggregation.
- Human professional review remains mandatory for engineering, navigation safety and consequential environmental decisions.
- Record prompts, model/provider/version, tool calls, data references, outputs, reviewer and decision where permitted.
- LLMs explain and orchestrate; they do not invent measurements, citations or deterministic calculation results.

## Phased implementation

A: registry/contracts, baseline metrics, model cards and audit lineage.
B: statistical and classical ML services, feature store and spatial-temporal validation.
C: remote-sensing CV, time-series and graph models with reproducible evaluation.
D: Bayesian/causal/scenario services and constrained multi-agent orchestration.
E: monitoring, drift alerts, champion/challenger evaluation and approval-based promotion.

No phase is complete merely because a library is listed as a dependency. Each capability needs code, tests, representative licensed data and measured evaluation.


### Experimental stream-model candidate — MyceliaNet (2026-12-18)

MyceliaNet is registered as a source-only research prototype in `catalog/models.json`; it is not an executable or production model. Its proposed ternary projections, LTC-inspired state, soft trees, Dirichlet evidence, signal diagnostics, associative recall and bandit router each require independent validation. The supplied parameter configuration contains 1,936 trainable parameters; the code still uses FP32 parameter storage and floating-point linear kernels, so it does not implement a 1.58-bit deployment. Its explicit-Euler recurrent step may be unstable for the configured time-constant range. FFT statistics cannot establish observation authenticity, and unverified inputs must not enter trusted memory based on that score.

The AI Orchestra's current scalar `ModelSignal` interface is not a suitable lossless contract for MyceliaNet's multi-class probabilities, abstention, uncertainty and recurrent state. A typed structured prediction envelope and explicit task-specific mapping are prerequisites. The candidate must remain isolated from evidence authority, memory trust decisions, navigation and all external actions. See [the detailed review and staged integration plan](MYCELIANET_RESEARCH_REVIEW.md).
