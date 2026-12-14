# GGE Threat Model

## Assets
User identities and credentials; project files; personal/location data; private land and infrastructure layers; sensitive species locations; API/provider keys; database and backups; model prompts and outputs; audit logs; software supply chain.

## Trust boundaries
Browser/mobile clients ↔ API ingress; API ↔ database/object storage; API ↔ external data providers; orchestration agents ↔ tools/MCP servers; administrators ↔ production control plane; public layers ↔ restricted layers.

## Threat scenarios and controls
| Threat | Example | Required controls |
|---|---|---|
| Credential theft | Stolen admin token | MFA, short token lifetime, rotation, anomaly alerts |
| Broken access control | User reads another tenant's project | Object-level authorization, tenant isolation, negative tests |
| Injection | Malicious query or uploaded metadata | Parameterized queries, schema validation, safe parsers |
| SSRF | User-supplied URL reaches cloud metadata | Egress allowlists, URL validation, private IP blocking |
| Resource exhaustion | Huge raster/archive or repeated API calls | Size limits, quotas, timeouts, async job isolation |
| Data leakage | Exact endangered-species coordinates exposed | Classification, field-level access, generalisation |
| Supply-chain compromise | Vulnerable package or poisoned model | Lockfiles, scanning, provenance, signed artifacts |
| Prompt/tool injection | Dataset text instructs agent to exfiltrate data | Treat content as untrusted, tool allowlists, permission gates |
| Integrity failure | CRS mismatch silently shifts features | CRS metadata, transformation checks, validation and audit |
| Insider misuse | Privileged export of restricted layers | Least privilege, approval, immutable audit trail |

## Risk process
Maintain an asset owner, threat scenario, likelihood, impact, existing controls, residual risk, treatment owner and review date. Reassess on major architecture changes, new providers, incidents and new data classes. This initial list is not a completed penetration test or certification.
