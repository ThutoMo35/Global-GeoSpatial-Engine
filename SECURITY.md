# Security policy

Do not publish credentials, access tokens, private location records, household-level personal data or sensitive species locations in issues or commits.

Report vulnerabilities privately through GitHub Security Advisories where enabled. Include affected version, impact and reproducible steps without exposing real user data.

Provider secrets must be injected through environment variables or a managed secret store. Production deployments must add authentication, authorization, rate limiting, secure logging, backup and retention controls before exposure to untrusted networks.
