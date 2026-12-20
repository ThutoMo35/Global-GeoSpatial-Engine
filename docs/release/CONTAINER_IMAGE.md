# GGE Container Image and Release Build

## Implemented container controls

- API image runs as UID/GID 10001 rather than root.
- Python base image is pinned to an OCI index digest.
- Python runtime dependencies are installed from a committed `uv.lock` in frozen mode.
- The lock-generation CI job uses a pinned uv release; on a same-repository pull request, it commits the first lockfile to the PR branch and verifies it on later runs.
- Image includes the application, country profiles and frontend assets.
- Image has a health check against `/health`.
- Development Compose uses the correct `GGE_ENVIRONMENT` setting and persists the writable data directory.
- Production Compose requires an immutable image digest, binds only to loopback, uses a read-only root filesystem, bounded tmpfs, dropped Linux capabilities, no-new-privileges and CPU/memory/PID limits.
- Docker build context excludes local secrets, caches and generated data.
- CI builds the image, emits SBOM/provenance attestations, and smoke-tests non-root runtime and health.

## Reproducibility validation

The build is locked at the Python dependency and base-image layers. A production release still requires a repeat-build comparison from the same source commit and lockfile, retention of the exact output image digest, SBOM and provenance, and review of the generated lockfile.

The image CI workflow does not publish or deploy an image. A successful smoke test is necessary but not sufficient for production approval.

## Commands

Development:
```bash
docker compose up --build
```

Production template (after a verified immutable image digest exists):
```bash
GGE_IMAGE=ghcr.io/OWNER/gge-api@sha256:VERIFIED_DIGEST docker compose -f compose.production.yaml up -d
```

The production template assumes a separately managed TLS ingress, secrets provider, database/object store and monitored persistent-volume/backup service. Those are separate release-readiness gates; this Compose file alone is not a production deployment.
