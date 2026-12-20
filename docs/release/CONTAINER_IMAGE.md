# GGE Container Image and Release Build

## Current implementation

- The API image runs as UID/GID 10001 rather than root.
- The image includes the application, country profiles and frontend assets.
- The image has a container health check against `/health`.
- The development Compose configuration uses the setting name read by Pydantic (`GGE_ENVIRONMENT`) and persists the writable data directory in a named volume.
- `compose.production.yaml` is a hardened deployment template: immutable image digest required, loopback-only published port, read-only root filesystem, bounded tmpfs, dropped Linux capabilities, no-new-privileges, PID/memory/CPU limits and persistent data volume.
- `.dockerignore` excludes local secrets, caches, generated data and Git metadata.
- `.github/workflows/container-image.yml` builds the image in CI, emits SBOM/provenance attestations and smoke-tests the non-root runtime and health check.

## Reproducibility gate — not yet complete

The project currently declares dependency version ranges in `pyproject.toml` and has no committed dependency lock file. The Python base image is an explicit version-family tag, not an immutable OCI digest. Therefore, a build from the same Git commit is not yet guaranteed to resolve byte-for-byte identical base layers and Python dependencies over time.

Before a production image may be called reproducible:

1. Generate and commit a reviewed `uv.lock` (or equivalent fully pinned lock with hashes) for Python 3.12.
2. Pin the exact Python base image by OCI digest and record the digest in the build metadata.
3. Make the Docker build install exclusively from the committed lock in frozen/locked mode.
4. Build twice from the same source commit and lock, compare image manifests/configuration, and document any expected non-deterministic metadata.
5. Retain the image digest, SBOM, provenance, source commit and lockfile together as the release record.

The current workflow is a container build and runtime smoke test, not proof of a reproducible release artifact. Do not publish or deploy an image until the gates above pass.

## Commands

Development:
```bash
docker compose up --build
```

Production template (after a verified immutable image digest exists):
```bash
GGE_IMAGE=ghcr.io/OWNER/gge-api@sha256:VERIFIED_DIGEST docker compose -f compose.production.yaml up -d
```

The production template assumes a separately managed TLS ingress, secrets provider, database/object store and monitored persistent-volume/backup service. Those are addressed by later release-readiness work; this Compose file alone is not a production deployment.
