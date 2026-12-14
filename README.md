# Global GeoSpatial Engine (GGE)

**A global, modular geospatial intelligence and decision-support platform.**

Copyright © 2026 ACM Studios Botswana. All Rights Reserved.

GGE is designed to bring geospatial data, environmental science, spatial analysis, engineering calculations, research evidence and AI-assisted workflows into one auditable platform. Botswana is the initial reference profile; country configuration and language are independent so the platform can expand globally.

> **Current status: foundation / MVP scaffold, version 0.1.1.** This repository contains a runnable API foundation, GeoJSON validation, deterministic spatial utilities, security headers and structured exception handling. It does not yet contain global authoritative datasets, trained specialist models, operational engineering solvers or production deployment. Those are staged integrations, not claims of current capability.

## MVP capabilities
- FastAPI service with health and metadata endpoints.
- GeoJSON FeatureCollection validation, coordinate bounds and geometry checks.
- Bounding-box, feature-count and geometry-type summaries.
- Geodesic area and distance helper functions using pyproj.
- Dataset provenance metadata model.
- Request IDs, baseline HTTP security headers and sanitised error responses.
- Unit tests and container-ready development setup.

## Repository map
```text
.
├── app/                  # API, core, models and spatial services
├── country_profiles/     # Global and Botswana starter profiles
├── docs/
│   ├── legal/            # EULA, terms, privacy, liability and notices
│   ├── security/         # Security architecture, threat model, response
│   └── operations/       # Error handling, release and backup
├── tests/
├── Dockerfile
├── docker-compose.yml
└── pyproject.toml
```

## Quick start
Python 3.11 or newer:
```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
uvicorn app.main:app --reload
pytest
```

API docs are at `http://127.0.0.1:8000/docs` in development; health is at `/health`. Interactive docs are disabled when GGE_ENV=production.

## API
- `GET /health`
- `GET /api/v1/info`
- `GET /api/v1/countries`
- `POST /api/v1/spatial/summary`

Errors use a standard JSON envelope and request ID. See [Error Handling](docs/operations/ERROR_HANDLING.md).

## Documentation
Start at [Documentation Index](docs/README.md). Legal drafts: [Legal Index](docs/legal/README.md). Security: [Security Index](docs/security/README.md). Operations: [Operations Index](docs/operations/README.md).

**Legal notice:** EULA, Terms, Privacy Notice, liability and disclaimer documents are draft templates, not legal advice or approved contracts. Complete all placeholders and obtain qualified legal/privacy review before production use. The Privacy Notice must match actual data flows, providers, retention and controller identity.

## Design principles
- Local-first and cloud-connectable; external providers are optional adapters.
- Deterministic calculations before AI interpretation.
- Every dataset should carry source, licence, date, CRS, units and quality metadata.
- Missing, stale, synthetic or uncertain data must be visible—not silently fabricated.
- WGS84 (EPSG:4326) is the exchange default; metric calculations require an appropriate projected CRS.
- Country profile and interface language are independent.
- Human review is required for consequential environmental, planning and engineering decisions.

## Planned architecture
1. PostgreSQL/PostGIS, DuckDB, raster/object storage and STAC catalogue.
2. Global country profiles, administrative boundaries, settlement hierarchies and CRS registry.
3. Spatial statistics, raster/vector processing, terrain and spatiotemporal analysis.
4. Climate, hydrology, groundwater, biodiversity, soils, pollution and EIA/EMP.
5. Civil, transport, water, geotechnical, construction and agricultural engineering modules.
6. Conservation, mobility, communications and infrastructure interaction.
7. Research discovery, evidence grading, citations and retraction tracking.
8. Specialist AI agents, model routing, memory and MCP/API gateway.
9. Independent verification, uncertainty, provenance and human approval.

## Data and scientific integrity
No API keys or private credentials belong in Git. Provider adapters must document authentication, coverage, attribution, rate limits, commercial-use conditions and data licences. OpenStreetMap data requires ODbL attribution and compliance. Third-party data, imagery, models and services retain their own terms. Synthetic fixtures are for tests only and are not observed evidence.

GGE is decision support, not professional certification. Do not use unverified outputs alone for structural design, drilling, water safety, land rights, environmental permitting or other high-consequence decisions. Protect sensitive species locations and personal/household data.

## Contributing and licence
See [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md), [Roadmap](docs/ROADMAP.md) and [Apache-2.0 licence](LICENSE). Third-party datasets, models, libraries and services are not relicensed by this repository.
