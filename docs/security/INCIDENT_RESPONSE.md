# GGE Security Incident Response Plan

## Severity
- SEV-1 Critical: confirmed major data exfiltration, compromise of privileged control plane, widespread service compromise or safety-critical integrity attack.
- SEV-2 High: confirmed unauthorised access to restricted data, significant service disruption or active exploitation.
- SEV-3 Moderate: contained vulnerability or limited incident without confirmed sensitive-data exposure.
- SEV-4 Low: suspicious activity or minor security issue with no demonstrated impact.

## Response stages
1. Prepare: maintain on-call contacts, access to logs, backups, provider contacts and legal/privacy escalation paths.
2. Detect and triage: record time, affected systems, reporter, indicators, data classes and confidence. Assign incident commander.
3. Contain: revoke tokens, disable compromised accounts/integrations, isolate affected services, block malicious traffic and preserve evidence.
4. Investigate: determine entry point, scope, persistence, affected records, data exfiltration and integrity impact. Keep a chain of custody.
5. Eradicate and recover: patch root cause, rotate secrets, rebuild from trusted artifacts, restore verified backups and monitor for recurrence.
6. Notify: legal/privacy lead assesses applicable regulator, customer, individual, insurer and contractual notification duties and deadlines. Do not assume one global deadline.
7. Learn: conduct a blameless review, assign corrective actions, update threat model and test controls.

## Evidence and privacy
Preserve relevant logs and forensic images with access controls and timestamps. Avoid collecting unrelated personal data. Do not expose secrets or sensitive coordinates in incident tickets. Restrict communications to authorised responders.

## Communications
Only the designated incident lead or authorised spokesperson may issue external statements. Statements must distinguish confirmed facts from investigation hypotheses. Do not speculate or promise that no data was affected before evidence supports that conclusion.

## Exercise cadence
Run tabletop exercises at least annually and after major architecture changes. Test credential compromise, restricted geospatial data exposure, ransomware/data loss and provider outage scenarios.

**Required before launch:** name the incident commander, privacy/legal contact, security contact, hosting provider contacts and out-of-hours escalation route.
