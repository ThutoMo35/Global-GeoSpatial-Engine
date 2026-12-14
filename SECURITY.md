# Security policy

## Supported versions
Security fixes are currently applied to the default branch. No formal long-term support or guaranteed patch window is offered until a release policy is published.

## Reporting a vulnerability
Do not publish exploit details, credentials, personal data or sensitive geospatial coordinates in public issues. Use GitHub's private vulnerability reporting / Security Advisories feature for this repository where available. If that channel is unavailable, contact: [INSERT VERIFIED SECURITY CONTACT EMAIL BEFORE PUBLIC RELEASE].

Include the affected commit/version, impact, safe reproduction steps and any proposed mitigation. Allow the maintainers reasonable time to investigate and coordinate a fix before public disclosure. Do not access, modify, exfiltrate or destroy data belonging to others while testing.

## Maintainer response
The maintainers should acknowledge reports, assess severity, reproduce in a controlled environment, scope affected versions, prepare a fix or mitigation, coordinate disclosure and publish an advisory when appropriate. Response targets must be set by the maintainers; no SLA is promised by this draft.

## Security baseline
See docs/security/SECURITY_ARCHITECTURE.md, docs/security/THREAT_MODEL.md and docs/security/INCIDENT_RESPONSE.md. The current MVP has baseline headers and safe error handling, but is not production-hardened and has no built-in authentication, authorization, tenant isolation or rate limiting.

## Scope
Only systems explicitly owned or authorised by the reporter may be tested. Do not perform denial-of-service, social engineering, physical attacks, privacy-invasive testing or destructive tests.
