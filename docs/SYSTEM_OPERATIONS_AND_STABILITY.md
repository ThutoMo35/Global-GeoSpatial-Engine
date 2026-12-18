# System Health, Protection and Maintenance

Status: development implementation. These endpoints are operational helpers, not a substitute for production monitoring, backups, identity management or host-level security.

## Health endpoints

- `GET /health/live`: process liveness only; it does not depend on optional packages, catalogues or external providers.
- `GET /health`: compact status summary.
- `GET /health/ready`: readiness based on required local catalogue/project checks. Returns HTTP 503 when a required local resource is invalid or missing.

## Protected diagnostics and maintenance

Configure a high-entropy secret outside source control:

```bash
export GGE_MAINTENANCE_TOKEN='use-a-long-random-secret-from-your-secret-manager'
```

Send it in the `X-GGE-Maintenance-Token` header.

- `GET /api/v1/system/diagnostics`: authenticated process, disk, catalogue and optional-module diagnostics.
- `POST /api/v1/system/maintenance/compact`: authenticated Python garbage collection.
- `POST /api/v1/system/maintenance/cleanup`: authenticated scratch-file cleanup. The request defaults to `{"dry_run": true}`; set `false` only after reviewing the preview.

If no maintenance token is configured, maintenance endpoints are disabled (HTTP 503). A missing or incorrect token is rejected. The token is compared in constant time.

## Decluttering and cleanup protections

Cleanup is limited to these fixed GGE-owned scratch paths:

- `temp/`
- `data/tmp/`

Only regular files at least 14 days old are eligible. Symlinks, directories, recent files and everything outside those paths are excluded. Each run is bounded to 2,000 scanned entries, 100 files and 100 MiB. The default is preview-only. Cleanup never targets user uploads, research quarantine, catalogues, source files, databases, logs, model weights or configuration.

## Defragmentation boundary

The compact operation runs Python garbage collection only. It does not rewrite databases or attempt filesystem defragmentation. Filesystem defragmentation is storage- and operating-system-specific; database compaction requires database-specific backup, lock, free-space and recovery procedures. Those operations must be separately engineered and scheduled by an operator.

## System protection

- Maintenance operations require a deployment secret and are disabled when it is not configured.
- Diagnostics are not exposed through the public health endpoints.
- Existing security middleware adds request IDs and defensive response headers.
- Cleanup is dry-run by default, path-restricted, age-restricted and bounded.
- Optional scientific packages are reported as capabilities, not startup requirements.
- External provider reachability, credentials, licence compliance, database integrity and data freshness are not inferred from local health checks.

## CI safeguards

The CI workflow now runs on pushes to `main`, `feature/**` and `fix/**`, on pull requests targeting `main`, and via manual dispatch. Lint and test jobs run independently so a test failure does not suppress lint results. The test job compiles application/test modules, validates catalogue JSON, and runs pytest.

A green CI result proves only that the configured checks passed in that CI environment. It does not certify production security, deployment health, geospatial data correctness or provider availability.
