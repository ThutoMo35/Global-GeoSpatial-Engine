# Changelog

All notable project changes are documented here. Code-level details remain traceable to Git commits and pull requests; this file is a human-readable release summary.

## Unreleased

### Added
- Seismic event ingestion from USGS ComCat FDSN, canonical ledger retrieval, magnitude-frequency and recurrence summaries, exploratory aftershock analysis, optional ObsPy waveform QC, multi-hazard theory/model registry, source catalogue and binary forecast-verification metrics.
- Explicit scientific guardrails separating earthquake prediction, probabilistic hazard assessment, forecasts and early warning; unsupported hazard models are marked as catalogue-only.


### Added
- Portable hardware capability detection with container-aware CPU/memory budgets, optional accelerator hints, adaptive browser presentation and a documented cross-device compatibility boundary.
 — system governance and usability

- Added a generated architecture endpoint with a live FastAPI route inventory and maintained layered blueprint.
- Added a protected change register with explicit proposal, approval, execution, failure, rejection, cancellation and rollback states.
- Added a separate SQLite audit ledger with a SHA-256 hash chain and integrity verification.
- Added request correlation IDs and privacy-conscious HTTP operational logs; request bodies, query strings and authorization headers are not logged.
- Added dashboard controls for architecture discovery, change proposals, lifecycle transitions, audit inspection and integrity checks.
- Added governance documentation, lifecycle tests and audit tamper-detection tests.
- Sensitive governance operations require the configured maintenance token. Approval identity is recorded but must be backed by an organizational identity provider for verified separation of duties.
