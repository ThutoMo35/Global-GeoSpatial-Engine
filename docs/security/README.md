# Security Documentation Index

- [Security Architecture and Controls](SECURITY_ARCHITECTURE.md)
- [Threat Model](THREAT_MODEL.md)
- [Incident Response Plan](INCIDENT_RESPONSE.md)
- [Repository Vulnerability Reporting](../../SECURITY.md)

The current API implements only baseline request IDs, response headers and safe exception responses. It does not yet implement authentication, authorization, tenant isolation, rate limiting, secrets management, a production WAF/SIEM or an independent security assessment. Follow the production checklist before exposing GGE to untrusted networks.
