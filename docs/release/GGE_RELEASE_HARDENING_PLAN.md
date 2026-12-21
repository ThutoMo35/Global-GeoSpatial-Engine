# GGE Release Hardening and Integration Plan

**Prepared:** 20 December 2026  
**Scope:** Global GeoSpatial Engine (GGE), globally configurable with Botswana as the initial reference implementation.  
**Release posture at planning time:** **NO-GO for public multi-user production.**  
**Change control:** Work is to be delivered in small, reviewable pull requests. No merge, production deployment, destructive migration, public release or secret rotation without explicit owner approval.

## 1. Objectives

Close the release blockers identified in the GGE audit while preserving existing geospatial, environmental, scientific research, country-profile and presentation capabilities. Integrate missing controls into the application and delivery platform rather than adding disconnected documentation-only safeguards.

Every workstream must produce:
- implementation in the correct application, infrastructure or CI layer;
- automated unit, integration, security or end-to-end tests appropriate to the control;
- updated operator and developer documentation;
- evidence from CI or staging;
- a recorded residual-risk decision where a control cannot be completed.

A feature is not production-ready merely because a route, page, model or configuration file exists.

## 2. Delivery sequence and release gates

### Phase 0 — Baseline, inventory and change control

**Purpose:** Establish a reliable starting point and avoid conflicting parallel work.

Actions:
1. Recheck the default branch, open PRs, branch protections, latest CI runs and current dependency state before every change set.
2. Map API routes, ingestion paths, data stores, background jobs, model tools, browser surfaces and country/language configuration.
3. Build a route-to-permission matrix and a data-flow/asset inventory.
4. Identify duplicate or overlapping PRs; preserve useful work and consolidate only after reviewing diffs and test results.
5. Add a release-blocker register with owner, severity, implementation PR, evidence, status and residual risk.

**Exit gate:** Architecture, data flows, route inventory and current CI baseline are recorded; no undocumented production assumptions remain.

### Phase 1 — Container and software supply-chain foundation

**Purpose:** Build a repeatable, least-privilege runtime that can safely host later controls.

Actions:
1. Pin base images and build tools by immutable digests; keep a committed dependency lock and install in frozen mode.
2. Keep CI read-only unless a narrowly scoped job demonstrably needs write access. Do not generate or commit dependency changes from routine validation.
3. Pin GitHub Actions to verified full commit SHAs and disable persisted checkout credentials where authenticated Git operations are not needed.
4. Compare two builds made from the same checked-out commit, lockfile, build arguments, platform, labels and exporter settings. Keep SBOM/provenance generation separate from the image-ID comparison.
5. Test the container with a non-root UID, read-only root filesystem, dropped capabilities, no-new-privileges, bounded CPU/memory/PIDs and explicit writable mounts.
6. Validate Compose configuration, environment names, health checks, signal handling and persistent-path permissions.
7. Generate an SBOM and vulnerability report for the candidate image; add signed provenance/image signing at the publishing stage, not by weakening the reproducibility check.
8. Ensure CI does not publish, deploy or expose an image.

**Exit gate:** Equivalent repeat-build comparison passes; hardened runtime smoke test and app health check pass; lockfile validation passes; image scan has no unaccepted critical/high findings; CI has least-privilege permissions.

### Phase 2 — Identity, authorization and tenant isolation

**Purpose:** Prevent anonymous access, cross-project access and cross-tenant data leakage.

Architecture direction:
- Integrate an OIDC/OAuth2 identity provider through a provider-neutral adapter. Use a well-supported managed provider or a self-hosted provider such as Keycloak as deployment options; do not hardwire one vendor into domain logic.
- Require MFA for privileged roles and use short-lived access tokens with secure refresh rotation and revocation.
- Define system, organisation and project scopes. Initial roles should include system administrator, organisation administrator, project owner, editor, analyst, viewer and tightly scoped service account.
- Enforce deny-by-default authorization in a central dependency/policy layer, then apply it at every route and every object lookup.
- Introduce tenant and project ownership fields for all tenant-owned resources. Use PostgreSQL row-level security as a defence-in-depth control when the production data layer is in place.
- Bind approvals to the authenticated reviewer, project, action, timestamp and immutable event record. A caller-supplied approval flag is not an authorization mechanism.
- Apply ownership and quota checks before expensive AI, imagery, export or workflow operations.

Implementation order:
1. User and organisation identity schema, token validation and current-user dependency.
2. Project membership and role/policy service.
3. Protected API routes and service-to-service identities.
4. Database row-level security and tenant-safe repositories.
5. Ownership-aware object storage keys and signed download URLs.
6. Migration of existing anonymous/demo routes to explicit public, authenticated or disabled states.

**Exit gate:** Anonymous requests cannot reach protected data or actions; cross-user and cross-tenant access tests fail closed; role matrix and project-ownership tests pass for every protected route.

### Phase 3 — API abuse protection and safe ingestion

**Purpose:** Control resource exhaustion, malicious uploads and untrusted remote data.

Actions:
1. Enforce request-body and header limits at ingress and application layers; set explicit connection, read, write and processing timeouts.
2. Apply route-aware rate limits, concurrency limits and per-user/project quotas. Use a shared rate-limit store for multiple API replicas.
3. Align per-file, multipart, decompressed archive, pixel-count, raster-cell, feature-count and total-job limits. Reject oversized data before expensive parsing wherever possible.
4. Keep uploads in a quarantine area outside the web root. Generate server-side object names; never trust user filenames or MIME headers.
5. Add malware scanning (for example, ClamAV or a managed scanning service) and quarantine/reject policy. Scan archives and extracted members under strict limits.
6. Keep ZIP traversal, symlink, compression-ratio and expanded-size checks; add limits for nested archives and parser CPU/memory.
7. Run risky document, archive, raster and vector parsing in isolated worker processes/containers with no ambient credentials or unrestricted network access.
8. Use safe media decoders and validate file signatures, declared MIME, actual format and decoded dimensions/duration. Re-encode accepted previews where appropriate.
9. Protect remote ingestion against SSRF, private/link-local metadata addresses, DNS rebinding, redirect abuse and unbounded downloads. Use allowlists for trusted providers where feasible.
10. Return stable error codes and correlation IDs without leaking parser internals, secrets or local paths.

**Exit gate:** Rate/size/quota tests pass; malformed and adversarial archives, raster/vector inputs and media files are rejected safely; resource ceilings and timeout behaviour are observed in tests.

### Phase 4 — Secrets, audit, privacy and observability

**Purpose:** Make access accountable and operations diagnosable without leaking sensitive data.

Actions:
1. Use a managed secret store or deployment secret mechanism; remove secrets from source, Docker layers, logs, browser assets and CI output.
2. Apply scoped service credentials, rotation procedures, expiry, emergency revocation and a documented break-glass process.
3. Add structured security and business audit events for logins, permission changes, exports, sensitive-layer access, approvals, model/tool execution, data deletion and administrative actions.
4. Record actor, tenant, project, action, target, decision, timestamp, correlation ID and outcome. Prevent application users from altering audit records; export them to append-only or immutable storage.
5. Redact credentials, tokens, personal information and sensitive geospatial coordinates in logs and traces.
6. Introduce OpenTelemetry traces, application metrics, structured logs and dashboards. Monitor API latency/errors, queue depth, job duration/failure, upload rejects, provider freshness, storage capacity and authentication anomalies.
7. Replace static health reporting with liveness/readiness checks and dependency health that distinguish an alive process from a ready service.
8. Define data classification, lawful purpose, access, retention and deletion policies by data type and country configuration. Provide tested export and deletion workflows, including derived artefacts and object versions.
9. Finalise privacy notice, security contact, incident ownership, response escalation and breach-notification procedures.

**Exit gate:** Secret-rotation exercise and audit tamper-resistance test pass; alerts fire for seeded incidents; retention/deletion tests prove that records and derived assets follow policy.

### Phase 5 — Production data plane and disaster recovery

**Purpose:** Replace single-node/demo persistence with a durable, scalable data platform.

Architecture direction:
- PostgreSQL with PostGIS as the authoritative production spatial database.
- Alembic or an equivalent central migration mechanism; SQLite remains an explicitly labelled local/test adapter only.
- S3-compatible object storage for documents, source datasets, raster products, exports and media. Use MinIO for local development and a managed/object-store service for production.
- STAC metadata catalogue and Cloud Optimized GeoTIFF (COG) conventions for raster assets; object keys and catalogue records must carry provenance, checksums, licence, acquisition time, CRS, extent, resolution and processing lineage.
- Separate transactional metadata from large binary objects. Store immutable source objects and versioned derived products where policy requires it.
- Redis or an equivalent managed service only for ephemeral cache, job coordination and distributed limits—not as the authoritative system of record.
- Background worker queues for expensive ingestion, analysis, model execution, media processing and exports.

Actions:
1. Inventory current SQLite and filesystem persistence; create explicit migration/adaptor boundaries.
2. Design tenant-safe schemas, indexes, PostGIS geometry/raster strategy, object metadata and lifecycle policies.
3. Add schema migrations and repeatable seed/reference-data import.
4. Add idempotent ingestion jobs, checksums, provenance lineage and retry/dead-letter behaviour.
5. Encrypt database, object store, transport and backups; use least-privilege database roles and scoped object-store access.
6. Automate encrypted, versioned backups and define recovery-point/recovery-time objectives with the project owner.
7. Test point-in-time database recovery, object restoration, catalogue consistency and application recovery on a clean staging environment.
8. Document data residency, country constraints, cross-border processing and deletion controls for multi-country projects.

**Exit gate:** Migration succeeds from a clean baseline and from the supported prior schema; restore exercise meets approved recovery objectives; no critical data loss or tenant-boundary failure occurs.

### Phase 6 — Staging, security assurance and rollback

**Purpose:** Prove the full system works outside a developer machine before release.

Actions:
1. Create an isolated staging environment from infrastructure-as-code, using the production topology with non-production data and separate credentials.
2. Enable protected main branch, required CI checks, review requirements, secret scanning and dependency/update automation.
3. Run unit, integration, migration, API-contract, tenant-isolation, upload-abuse, browser, geospatial regression and performance tests.
4. Run SAST, dependency and container scanning, secret scanning, DAST and an independent penetration test. Prioritise OWASP API Security Top 10 and relevant geospatial/data risks.
5. Validate provider adapters against real provider responses and known reference datasets; label synthetic data explicitly and never mix it with production observations.
6. Validate scientific and AI outputs with reference datasets, uncertainty estimates, model/data lineage, drift checks and human review for consequential recommendations.
7. Execute deployment, schema migration, failed-deployment and rollback drills. Use backward-compatible expand/migrate/contract schema changes.
8. Test incident response, alert escalation, backup restoration and credential revocation.

**Exit gate:** No unresolved critical/high security issue without formally approved risk acceptance; staging regression passes; rollback and restore drills succeed; release owner signs the evidence register.

### Phase 7 — Browser, media and mobile acceptance

**Purpose:** Verify real user workflows and media playback on target platforms.

Actions:
1. Keep automated Playwright coverage for Chromium, Firefox and WebKit; assert successful image, SVG, map, document, audio and video rendering.
2. For audio/video, test play-request resolution, playing/canplay events, ready state, duration, seeking, muted/autoplay policy, codec errors, subtitles and offline behaviour.
3. Verify supported codecs and media formats explicitly; do not equate metadata detection with successful playback.
4. Test native Android and iOS devices or a credible real-device cloud, including screen sizes, memory pressure, interrupted networks, orientation and background/foreground transitions.
5. Validate keyboard, screen reader, contrast, touch targets, offline state, recovery after network loss and large geospatial views.
6. Capture platform/browser/device versions and results as release evidence.

**Exit gate:** All supported platform/workflow combinations pass or have a documented compatibility fallback; unsupported formats produce clear user-facing guidance.

## 3. Cross-cutting GGE requirements

These controls apply to every phase:

- **Country and language configuration:** country selection is explicit and independent of device location. Country profiles govern jurisdiction, standards, units, climate/geography defaults and data residency; language governs UI, chatbot, voice and document language. Multi-country projects require an explicit project scope.
- **Scientific provenance:** source, provider, licence, DOI/reference verification, retrieval time, checksum, transformations, analyst/model version and uncertainty must remain traceable. Claims and recommendations must link to evidence.
- **Synthetic-data boundaries:** synthetic, simulated, interpolated, modelled and observed values must remain distinguishable in storage, APIs, maps, charts and exports.
- **Sensitive geospatial safety:** restrict exact critical-infrastructure, sensitive-species and personal-location data; generalise public views; audit access and exports.
- **AI/tool controls:** isolate prompt-injection-prone retrieved content, apply tool allowlists and per-user permissions, validate outputs, log tool execution and require human approval for consequential actions.
- **Model governance:** maintain a model registry, evaluation datasets, baseline metrics, drift checks, versioned weights/configuration and rollback. Research candidate models are not production models until independently evaluated.
- **Accessibility and offline:** design for constrained connectivity and field use while ensuring offline data is encrypted, access-controlled, revocable and synchronised safely.

## 4. Working method and change control

For each phase:
1. Re-read the relevant files and current branch state.
2. Write explicit acceptance criteria and test cases before implementation.
3. Implement in a dedicated branch/PR with narrow scope and no unrelated refactoring.
4. Run local static checks and the full relevant CI suite.
5. Review diffs for security regressions, compatibility and accidental feature removal.
6. Record actual CI/staging evidence, unresolved issues and rollback steps.
7. Keep the PR in draft until its gate passes; request review before merge.
8. Merge only after owner approval. Deploy only through a separately approved release process.

Avoid large one-shot rewrites. Prefer small, reversible changes and expand/migrate/contract database migrations. Do not silently change existing scientific calculations, model outputs, country profiles or API contracts.

## 5. Current work item

**Phase 1 — container foundation (PR #19):**
- Existing evidence: the GGE test/lint workflow passed on the audited revision.
- Known defect: the previous reproducibility test compared an image built with SBOM/provenance attestations to a second build without those attestations. This was not an equivalent-build comparison.
- Corrective change prepared: use identical Buildx configuration for both local image builds; isolate attestations from the image-ID comparison; change CI permissions from repository write to read-only; remove CI-generated lockfile commits; pin validation actions to verified full commit SHAs; add hardened runtime smoke-test flags.
- Pending evidence: the revised workflow must pass on the new commit. The non-root, read-only-rootfs and health checks must execute, not be skipped.
- Still outstanding after Phase 1: identity/tenant isolation, rate limits and scanning, secrets/audit/monitoring, production data plane and recovery, staging security assessment, and real-device playback tests.

## 6. Release decision

GGE remains **NO-GO** for public multi-user production until all seven phase gates have objective evidence and the release owner approves the residual-risk register. Passing the container build alone does not authorise production use. No PR merge, production deployment or release is authorised by this plan.
