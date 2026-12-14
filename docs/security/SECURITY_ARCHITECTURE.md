# GGE Security Architecture and Controls

**Status:** Security baseline and implementation requirements. This document distinguishes implemented controls from controls required before production.

## Security objectives
Confidentiality, integrity, availability, accountability, privacy by design, least privilege, secure defaults and recoverability.

## Implemented in the current API foundation
- Request correlation ID: accept a valid bounded client ID or generate a UUID; return it in the response.
- Baseline HTTP security headers.
- Sanitised JSON error responses with stable error codes and correlation IDs.
- Server-side exception logging; internal stack traces are not returned to clients.
- Input schema validation and GeoJSON geometry/range validation.
- Environment-based configuration; example environment file contains no real credentials.

These controls are not a complete security programme. The current MVP does not yet implement user authentication, role-based authorization, tenant isolation, API-key management, rate limiting, CSRF protection for browser sessions, encryption-at-rest configuration, secrets vault, WAF, SIEM, backup restoration tests or a production penetration test.

## Required production controls
1. Identity: OIDC/OAuth2 integration, MFA for privileged users, short-lived access tokens, secure refresh-token rotation and account recovery.
2. Authorization: deny by default; RBAC/ABAC, tenant isolation, project/data-layer permissions and object-level checks on every request.
3. Secrets: managed secret store, rotation, scoped credentials, no secrets in source, logs, images or client bundles.
4. Transport/storage: TLS 1.2+ (prefer TLS 1.3); encryption at rest for databases, object stores, backups and sensitive exports; managed key rotation.
5. API protection: request size limits, rate limits, quotas, timeouts, pagination, allowlisted CORS, SSRF protections, upload scanning and abuse detection.
6. Data protection: classification, minimisation, masking, retention/deletion workflows, restricted geospatial layers and audited exports.
7. Application security: dependency pinning/updates, SAST, secret scanning, dependency vulnerability scanning, SBOM, signed releases and code review.
8. Operations: centralised security logs, alerting, immutable audit trail, backup/restore tests, incident runbooks, patch SLAs and disaster recovery.
9. AI safety: prompt-injection isolation, tool allowlists, permission checks, output validation, sensitive-data filtering and human approval for consequential actions.
10. Geospatial safety: protect critical infrastructure and sensitive species locations; generalise public views; validate uploaded archives and raster/vector resource consumption.

## Secure deployment checklist
- [ ] Authentication and authorization active.
- [ ] HTTPS enforced at ingress; trusted proxy configuration reviewed.
- [ ] CORS origins explicit; never wildcard with credentials.
- [ ] Rate and request-size limits configured.
- [ ] Secrets injected by secret manager.
- [ ] Database least-privilege roles and encrypted backups configured.
- [ ] Logs redact credentials, tokens, personal data and exact sensitive coordinates.
- [ ] Monitoring, alerting and incident contacts tested.
- [ ] Vulnerability scans and independent security assessment completed.
- [ ] Restore test and retention/deletion tests passed.
- [ ] Security owner and risk acceptance recorded.

## Security reporting
Use the repository private vulnerability reporting or the contact documented in SECURITY.md. Do not publish exploit details or personal data in public issues.
