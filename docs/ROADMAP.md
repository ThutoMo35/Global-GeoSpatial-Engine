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

## Phase 4 — Engineering and planning
Water, civil, transport, soil/geotechnical, construction and agricultural modules; settlement capacity, infrastructure access, spatial planning and professional review gates.

## Phase 5 — Research and AI orchestration
Lawful scholarly discovery, evidence grading, citations, specialist agents, model routing, MCP/API gateway, memory, audit trails and independent verification.

## Release gates
Each phase requires tests, documentation, data/licence review, security review and a rollback path. An adapter or interface alone does not make a feature operational.
