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
- [x] PR #22: spatial patch-based population scenario engine using bounded WGS84 GeoJSON habitat polygons; regression tests passed.
- [x] PR #22: habitat suitability response to per-patch rainfall, temperature, normalized vegetation support and habitat quality; units and caller-supplied response assumptions documented.
- [x] PR #22: distance-limited dispersal through GGE's shared WGS84 geodesic utility, disease/invasive pressure scenarios, bounded Monte Carlo parameter perturbations and exploratory sensitivity correlations; zero-growth/zero-pressure dispersal conservation regression test included.
- [x] PR #22: map-ready GeoJSON population estimates, empirical uncertainty intervals and explicitly modelled ecological-stress hotspot screening; lightweight SVG patch-footprint view in the browser workspace.
- [x] PR #22: read input from the existing append-only temporal layer store and optionally persist explicitly labelled model output to a separate layer.
- [x] PR #22: metadata-declaration and unit audit for patch inputs, including missing licence/species-response warnings and ISO-8601 timezone validation for inline observation timestamps; temporal snapshot regression tests verify latest-version selection. No external source, licence or scientific claims are independently verified.
- [x] PR #22: all returned modelled features use explicit modelled provenance labels; input source/status/model labels are retained as lineage metadata, with inline and temporal-persistence regression coverage.
- [ ] Species-specific response calibration, actual raster-pixel and climate/vegetation provider ingestion, multi-species and spatial predator-prey coupling, seasonal/time-varying forcing, detection bias and independent spatial-temporal validation.
- [x] PR #22 validates timezone-aware ISO-8601 timestamps for temporal snapshot reads and model-output persistence; naive timestamps are rejected before store access.
- CI evidence: current PR #22 head and checks are tracked directly in the [pull request](https://github.com/ThutoMo35/Global-GeoSpatial-Engine/pull/22); CI passing is an implementation/regression check, not ecological calibration or production validation.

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
