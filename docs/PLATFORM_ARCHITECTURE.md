# GGE Integrated Platform Architecture

Copyright © 2026 ACM Studios Botswana. All Rights Reserved.

GGE starts as a modular monolith with isolated workers; split services only when scale, fault isolation or security requires it. Stable versioned APIs and domain events allow modules to run alone or in workflows.

1. Operator frontend: minimal dashboard and task workspaces.
2. API gateway: authentication, validation, rate limits, tenant/role policy and request IDs.
3. Workflow engine: durable jobs, retries, idempotency, cancellation and approval gates.
4. Domain services: GIS, EO, climate, hydrology, soil, biodiversity, demographics, EIA, planning, engineering, research, documents and statistics.
5. AI orchestration: specialist models, ensembles, retrieval and bounded planning; AI never owns permissions.
6. Verification: provenance, licence, schema, CRS, units, temporal checks, corroboration, uncertainty, outlier triage and audit.
7. Data plane: PostGIS vectors, object storage/COGs for rasters and documents, DuckDB analytics, metadata catalogue and optional vector database.
8. Provider adapters: isolated connectors with quotas, health checks, retries, circuit breakers and licence metadata.

## Drivers and keys
config/drivers.json defines pluggable drivers and environment-variable names. All are disabled by default. Secret references are configuration; secret values come only from an approved secret manager/deployment environment. Do not create dummy API keys or bypass quotas. Public endpoints that need no key remain keyless.

## Data contract
Every asset records provider/dataset/version, licence, citation, source URI, retrieval time, observation period, processing level, checksum, media type, geometry/CRS, datum, units, resolution, nodata, uncertainty, quality flags, transformation history, access class and retention class.

## Tandem operation and isolation
Each module has a capability manifest and stable input/output schema. Modules run independently against local fixtures or provider adapters, or compose into workflows. Shared identity/policy enforces least privilege. Event envelopes carry event ID, tenant, actor, correlation ID, schema version, provenance and timestamp. Retries are idempotent. Failed dependencies degrade safely; no module bypasses failed verification.

## Frontend/backend
The browser calls same-origin versioned APIs. No provider secrets or privileged calls in browser code. Long jobs use job IDs and status polling/events. Uploads are quarantined and processed in isolated workers. Reports link to evidence and audit records.

## Delivery sequence
1. Repair CI and branch protections.
2. Add typed provider registry and connector framework.
3. Add durable job queue and workflow state.
4. Add OIDC/MFA, RBAC/ABAC and tenant isolation.
5. Add PostGIS and object/raster storage, migrations and backups.
6. Connect approved data providers.
7. Add verification gates and immutable audit.
8. Build map/workspace frontend against stable APIs.
9. Add model registry, evaluation, drift monitoring and controlled promotion.
10. Run threat modelling, restore drills and penetration testing.
