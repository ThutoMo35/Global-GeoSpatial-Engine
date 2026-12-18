# GGE Architecture, Governance and Change Management

## Architecture blueprint
`GET /api/v1/governance/blueprint` exposes the runtime route inventory and maintained layered architecture. The route inventory is generated from the FastAPI application so it cannot drift independently. The layer/component descriptions remain maintained architecture documentation and must be reviewed when major modules change.

## Logging and audit
Operational application logs continue to use Python logging and the configured `GGE_LOG_LEVEL`; send stdout/stderr to the deployment's log collector. Do not log credentials, authorization headers, raw uploaded data, tokens or sensitive personal information. The governance audit store is separate from routine debug logs and records explicit operator/system events. It uses an append-only SQLite table with a SHA-256 hash chain; this is tamper-evident, not tamper-proof. Restrict database filesystem access and export signed/off-host backups for stronger guarantees.

## Change register lifecycle
Changes are proposed, approved, started, implemented, failed, rejected, cancelled or rolled back. Approval requires a distinct approver identity field, but the application cannot independently authenticate that identity or enforce separation of duties without an organization identity provider. Critical/high-risk changes should require independent review, backup, maintenance window, tests, rollback and post-change verification.

## Update management
This register records and governs changes; it does not silently update production. Use Git commits and pull requests as the source of truth for code diffs, CI as the verification gate, versioned dependency lockfiles for dependencies, and release tags for deployable versions. Do not apply automatic production migrations or package upgrades without explicit approval and backup.

## Usability
The dashboard includes a system governance panel with a live architecture view, searchable change register, audit-chain verification and proposal/transition forms. Sensitive actions require the maintenance token. Read-only blueprint is available without a token.

## API
- `GET /api/v1/governance/blueprint`
- `POST /api/v1/governance/changes`
- `GET /api/v1/governance/changes`
- `POST /api/v1/governance/changes/{change_id}/transition`
- `GET /api/v1/governance/audit`
- `GET /api/v1/governance/audit/verify`
- `POST /api/v1/governance/audit/events`

Set `GGE_MAINTENANCE_TOKEN` to enable protected endpoints. Set `GGE_GOVERNANCE_DB` to move the governance database from its default local path.
