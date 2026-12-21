# GGE Container Image and Release Build

## Implemented container controls

- API image runs as UID/GID 10001 rather than root.
- Python base image is pinned to an OCI index digest; the build applies current Debian Trixie package security/stable updates before installing the application runtime.
- Python runtime dependencies are installed from a committed `uv.lock` in frozen mode.
- Image includes the application, country profiles and frontend assets.
- Image has a health check against `/health`.
- Development Compose uses the correct `GGE_ENVIRONMENT` setting and persists the writable data directory.
- Production Compose requires an immutable image digest, binds only to loopback, uses a read-only root filesystem, bounded tmpfs, dropped Linux capabilities, no-new-privileges and CPU/memory/PID limits.
- Docker build context excludes local secrets, caches and generated data.
- Python bytecode precompilation is disabled in the image build; the runtime also disables bytecode writes so timestamp-based `.pyc` output cannot introduce nondeterministic layers.
- The runtime imports the checked-in application source directly through an explicit `PYTHONPATH`; the final image does not build and install a local project wheel.
- The container validation workflow checks both Compose configurations, compares clean OCI rebuild manifest/config/layer digests, smoke-tests the hardened runtime, generates a CycloneDX SBOM, and scans operating-system and library vulnerabilities with Trivy.

## Reproducibility validation

The validation workflow pins the Python and uv base-image inputs and supplies a fixed `SOURCE_DATE_EPOCH`. Debian package updates are fetched during the build, so the exact package repository state is not yet immutable across different build dates; the no-cache repeat-build check verifies equivalent output within a single CI run. Fully time-pinned OS package inputs remain a Phase 1 reproducibility item if the security-updated image does not meet that stronger standard. It exports two OCI image layouts using the same Buildx exporter options, rebuilds the second without cache, and compares the manifest, image-config and ordered layer digests. The workflow separately loads a runtime image for the hardened container smoke test and security scan.

A passing repeat-build comparison is required before Phase 1 can be closed. If the digests differ, the failure must be diagnosed; the check must not be bypassed or weakened.

## Security and SBOM evidence

The workflow generates a CycloneDX SBOM for the candidate image and retains it as a GitHub Actions artifact for 30 days. Trivy scans OS and application-library packages and fails on CRITICAL or HIGH vulnerabilities, including findings without a fix. Findings must be triaged and explicitly accepted or remediated; a successful scan does not replace application security review or penetration testing.

## Release boundaries

The image CI workflow does not publish or deploy an image. Signed provenance and image signing remain release-stage controls and must be implemented before a production image is published. A successful build, vulnerability scan and smoke test are necessary but not sufficient for production approval.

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
