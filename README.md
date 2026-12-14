# Global GeoSpatial Engine (GGE)

**A global, modular geospatial intelligence and decision-support platform.**

Copyright © 2026 ACM Studios Botswana. All Rights Reserved.

GGE brings geospatial data, environmental science, spatial analysis, engineering calculations, research evidence and AI-assisted workflows into one auditable platform. Botswana is the initial reference profile; country configuration and language are independent for global expansion.

> **Current status: foundation / MVP scaffold, version 0.2.0.** The API foundation now includes deterministic spatial utilities, baseline security headers, structured exception handling, pluggable AI ensemble contracts, fail-safe primitives, vector novelty scoring and quarantined UTF-8 text upload with extractive preview. It does not yet include trained production models, a vector database, identity/RBAC, malware scanning, PDF/DOCX/OCR, semantic multi-document synthesis, STT/TTS providers, global authoritative datasets or production deployment.

## Current API
- GET /health
- GET /api/v1/info
- GET /api/v1/countries
- POST /api/v1/spatial/summary
- POST /api/v1/documents/upload
- GET /api/v1/documents/{document_id}/synthesis

Document intake currently accepts UTF-8 TXT, MD, CSV and JSON files up to 10 MiB. Files are stored under a quarantine directory; configure GGE_UPLOAD_DIR to a private, non-web-accessible location. Authentication, tenant ownership, malware scanning, encrypted storage, retention and deletion controls must be added before production exposure.

## AI and security design
The AI orchestra exposes adapter contracts for backpropagation-trained networks, random forests and bounded decision-tree lookahead. CNN, temporal, graph and anomaly-detection specialists are documented as planned model families. No trained model weights are bundled. AI outputs are advisory; deterministic policy remains the security authority.

A fail-safe state controller and cosine-similarity novelty helper are included. These are foundational primitives, not a complete security platform. Authentication, MFA, RBAC/ABAC, tenant isolation, vector database, secrets vault, rate limiting, SIEM and penetration testing remain outstanding.

## Quick start
Python 3.11 or newer:
```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
uvicorn app.main:app --reload
pytest
```

API docs are at http://127.0.0.1:8000/docs in development; disabled in production.

## Documentation
Start at [Documentation Index](docs/README.md). See [AI Orchestra](docs/AI_ORCHESTRA.md), [Dynamic Vector Security](docs/SECURITY_DYNAMIC_VECTOR.md), [Document and Voice Design](docs/DOCUMENTS_AND_VOICE.md), [Legal Index](docs/legal/README.md), [Security Index](docs/security/README.md), and [Operations Index](docs/operations/README.md).

Legal documents are draft templates, not legal advice or approved contracts. Complete placeholders and obtain qualified legal/privacy review before production use.

## Design principles
- Deterministic calculations before AI interpretation.
- Every dataset carries source, licence, date, CRS, units and quality metadata.
- Missing, stale, synthetic or uncertain data must be visible—not fabricated.
- WGS84 (EPSG:4326) is the exchange default; metric calculations require an appropriate projected CRS.
- Country profile and interface language are independent.
- Human review is required for consequential environmental, planning and engineering decisions.
- Synthetic fixtures are tests only, never measured environmental evidence.

## Planned platform
PostgreSQL/PostGIS, DuckDB, raster/object storage, STAC, global country profiles, climate/hydrology/biodiversity/soil/EIA, engineering solvers, research evidence, specialist AI agents, memory, MCP/API gateway, independent verification and human approval.

GGE is decision support, not professional certification. Protect sensitive species coordinates and personal/household data. Third-party datasets, imagery, models and services retain their own licences and terms.

See [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md), [Roadmap](docs/ROADMAP.md) and [Apache-2.0 licence](LICENSE).
