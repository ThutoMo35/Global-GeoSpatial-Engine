# Global GeoSpatial Engine (GGE)

**A global, modular geospatial intelligence and decision-support platform.**

Copyright © 2026 ACM Studios Botswana. All Rights Reserved.

GGE is designed to bring geospatial data, environmental science, spatial analysis, engineering calculations, research evidence and AI-assisted workflows into one auditable platform. Botswana is the initial reference profile; country configuration and language are independent so the platform can expand globally.

> **Current status: foundation / MVP scaffold.** This repository contains a runnable API foundation, validated GeoJSON ingestion, deterministic spatial utilities, health/status endpoints and tests. It does not yet contain global authoritative datasets, trained specialist models, operational engineering solvers or production deployment. Those are staged integrations, not claims of current capability.

## Design principles

- Local-first and cloud-connectable; external providers are optional adapters.
- Deterministic calculations before AI interpretation.
- Every dataset should carry source, licence, date, CRS, units and quality metadata.
- Missing, stale, synthetic or uncertain data must be visible—not silently fabricated.
- WGS84 (EPSG:4326) is the exchange default; metric calculations require an appropriate projected CRS.
- Country profile and interface language are configured independently.
- Human review is required for consequential environmental, planning and engineering decisions.

## MVP capabilities

- FastAPI service with health and metadata endpoints.
- GeoJSON FeatureCollection validation and ingestion.
- Coordinate range and geometry validation.
- Bounding-box, feature-count and geometry-type summaries.
- Deterministic geodesic area and distance helpers using pyproj.
- Dataset provenance metadata model.
- Unit tests and container-ready development setup.

## Repository map

```text
.
├── app/
│   ├── api/routes/
│   ├── core/
│   ├── models/
│   └── services/
├── country_profiles/
│   ├── global.json
│   └── botswana.json
├── docs/
├── tests/
├── .env.example
├── Dockerfile
├── docker-compose.yml
├── pyproject.toml
└── README.md
```

## Quick start

Python 3.11 or newer is recommended. Use a virtual environment.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/docs` for the interactive API documentation and `http://127.0.0.1:8000/health` for the health check.

Run tests:

```bash
pytest
```

Docker:

```bash
docker compose up --build
```

## API overview

- `GET /health` — process health.
- `GET /api/v1/info` — service version and declared MVP capabilities.
- `GET /api/v1/countries` — available country profiles.
- `POST /api/v1/spatial/summary` — validate and summarize a GeoJSON FeatureCollection.

Example request body for `/api/v1/spatial/summary`:

```json
{
  "type": "FeatureCollection",
  "features": [
    {
      "type": "Feature",
      "properties": {"name": "example point"},
      "geometry": {"type": "Point", "coordinates": [25.9, -24.6]}
    }
  ]
}
```

Coordinates in GeoJSON are longitude, latitude in WGS84. The API rejects out-of-range coordinates and invalid geometries. This endpoint is a lightweight MVP validator, not a replacement for full GIS topology/quality-control workflows.

## Planned architecture

1. **Data foundation:** PostgreSQL/PostGIS, DuckDB, raster/object storage, STAC catalogue and provider adapters.
2. **Global geography:** country registries, administrative boundaries, settlement hierarchies, local CRS registries, map styles and coverage/licence metadata.
3. **Spatial intelligence:** raster/vector processing, density, hotspots, interpolation, overlays, terrain and spatiotemporal analysis.
4. **Environmental intelligence:** climate, rainfall, drought, desertification, hydrology, groundwater, soils, biodiversity, pollution and EIA/EMP workflows.
5. **Engineering intelligence:** civil, transport, water, soil/geotechnical, construction and agricultural calculation modules with validation and professional review gates.
6. **Conservation, mobility and connectivity:** protected areas, corridors, roads, rail, aviation, communications and infrastructure interaction.
7. **Research intelligence:** lawful scholarly discovery, evidence grading, citation management and source/retraction tracking.
8. **AI orchestration:** specialist agents, retrieval, model routing, memory and MCP/API gateway—always grounded in cited data and deterministic tools.
9. **Independent verification:** schema checks, CRS/unit checks, uncertainty reporting, provenance, audit trails and human approval.

## Data and provider policy

No API keys or private credentials belong in Git. Copy `.env.example` to `.env` for local configuration. Provider adapters must document authentication, coverage, attribution, rate limits, commercial-use conditions and data licences. Do not assume that public access means unrestricted reuse.

OpenStreetMap data requires ODbL attribution and compliance. Satellite, biodiversity, demographic, cadastral and commercial imagery datasets each retain their own terms. Synthetic fixtures are for software tests only and must never be represented as observed environmental or engineering data.

## Safety and scientific integrity

GGE is decision support, not a professional certification system. Predictions must expose assumptions, training/evaluation scope and uncertainty. Do not use unverified outputs for structural design, drilling, water safety, land rights, environmental permitting or other high-consequence decisions. Sensitive species locations and personal/household data require access controls and minimisation.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md) and [docs/ROADMAP.md](docs/ROADMAP.md). Contributions should include tests, provenance/licensing notes where relevant, and explicit limitations.

## Licence

The repository's source-code licence is Apache-2.0. Third-party datasets, models, libraries and services are **not** relicensed by this repository; their own terms apply.
