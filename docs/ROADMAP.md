# GGE roadmap

## Phase 0 — Foundation
- [x] Public repository and modular Python package.
- [x] FastAPI health, metadata and country-profile endpoints.
- [x] GeoJSON validation, summary and geodesic utility functions.
- [x] Basic tests and container development files.

## Phase 1 — Spatial data platform
PostgreSQL/PostGIS, DuckDB, raster/object storage, STAC catalogue, provenance/licence registry, ingestion pipelines and CRS/topology QA.

## Phase 2 — Global geography and maps
Country registry, administrative hierarchy adapters, MapLibre 2D, optional Cesium 3D, imagery adapters and data-coverage indicators.

## Phase 3 — Environmental and spatial intelligence
Climate, rainfall, drought, vegetation, land degradation, hydrology, groundwater, biodiversity, botany, conservation, soil, pollution and EIA workflows; spatial statistics and uncertainty-aware modelling.
- [x] Initial ecological metrics and research catalogue.
- [x] Bounded predator-prey scenario simulator (classical Lotka–Volterra and logistic prey/Holling type II); calibration and independent validation remain future work.
- [ ] Draft PR #22: spatial patch-based population scenario engine using WGS84 GeoJSON habitat polygons (implementation submitted; CI/review pending).
- [ ] Draft PR #22: habitat suitability response to per-patch rainfall, temperature, normalized vegetation support and habitat quality (CI/review pending).
- [ ] Draft PR #22: distance-limited geodesic dispersal, disease/invasive pressure scenarios, bounded Monte Carlo parameter perturbations and exploratory sensitivity correlations (CI/review pending).
- [ ] Draft PR #22: map-ready GeoJSON population estimates, uncertainty intervals and modelled ecological-stress hotspot screening (CI/review pending).
- [ ] Draft PR #22: read input from the existing append-only temporal layer store and optionally persist explicitly labelled model output to a separate layer (CI/review pending).
- [ ] Species-specific response calibration, observed climate/vegetation provider ingestion, multi-species and predator-prey spatial coupling, seasonal/stochastic forcing, detection bias and independent spatial-temporal validation.

## Phase 4 — Engineering and planning
Water, civil, transport, soil/geotechnical, construction and agricultural modules; settlement capacity, infrastructure access, spatial planning and professional review gates.

## Phase 5 — Research and AI orchestration
Lawful scholarly discovery, evidence grading, citations, specialist agents, model routing, MCP/API gateway, memory, audit trails and independent verification.

## Release gates
Each phase requires tests, documentation, data/licence review, security review and a rollback path. An adapter or interface alone does not make a feature operational.

## Phase 6 — Navigation, positioning and field devices
- [x] Capability-driven adapter catalogue with Android Auto, AAOS, CarPlay, GNSS, RTCM/NTRIP and survey-instrument boundaries.
- [x] Passive local device discovery and exact vehicle/head-unit compatibility evaluation that never claims installability.
- [x] Bounded GPX 1.1, KML 2.2 and RFC 7946 GeoJSON import/export with round-trip tests and explicit vertical-datum safeguards.
- [x] Metadata-only offline map package manifest contract with source rights declarations, bounded assets, expiry/staleness and fail-closed readiness status.
- [ ] Local route persistence, signed package manifests, asset checksum verification, atomic installation and offline route execution.
- [ ] Self-hosted OSRM/Valhalla/GraphHopper adapter and country coverage/quality tests.
- [ ] Android phone GNSS UI, fix-quality reporting, offline routing and safe loss-of-fix fallback.
- [ ] Receiver-specific NMEA/RTCM/NTRIP adapters after licence, receiver, caster and field verification.
- [ ] Android Auto/AAOS and CarPlay applications after platform eligibility, entitlement, review and device certification.
- [ ] Honda Fit and other vehicle trials using exact regional head-unit model, part number, OS and firmware.

## Phase 7 — Model governance and geospatial AI evaluation
- [x] Initial static model candidate registry with separate code, weights, training-data and third-party licence fields, upstream revisions, hardware notes and GGE evaluation status.
- [ ] Runtime model/provider registry with immutable weight acquisition, verified checksums, adapter health, measured hardware requirements and approval-based model promotion.
- [ ] Spatially and temporally blocked evaluation, baselines, calibration, uncertainty and confidence intervals.
- [ ] Model cards, dataset cards, provenance, drift monitoring, abstention and human-approval gates.
- [ ] Botswana and SADC transfer/generalisation tests before operational use of global foundation models.

## Phase 8 — Statistical and quantitative risk methods
- [x] Historical Sharpe, Sortino, maximum drawdown, empirical VaR, expected shortfall and benchmark beta in the allowlisted algorithm registry, with implementation/test links and explicit input conventions (draft PR #3; not merged).
- [ ] Rolling/conditional risk, extreme-value methods, scenario stress testing and backtesting with time-aware validation and uncertainty reporting.
- [ ] Domain-specific risk adapters for environmental, infrastructure and project-risk series; do not treat financial return metrics as substitutes for physical-hazard or engineering risk models.
