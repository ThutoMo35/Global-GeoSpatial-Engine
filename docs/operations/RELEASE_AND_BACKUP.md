# Release, Backup and Recovery

## Release gates
- Unit and integration tests pass.
- Dependency and secret scans reviewed.
- Database migrations tested on a copy.
- Data licences and provider changes reviewed.
- Security and privacy impact assessed.
- Release notes, rollback plan and owner recorded.
- Staging smoke tests pass before production promotion.

## Backups
Define RPO and RTO with the service owner before launch. Back up databases, object storage, configuration and encryption-key recovery material using separate access controls. Encrypt backups and test restoration, not merely backup creation. Ensure retention and deletion policies account for replicas and backups.

## Recovery
Document restore order, integrity verification, credential rotation, DNS/ingress changes and user communications. Never restore compromised artifacts without validation. Record recovery decisions and residual data loss.
