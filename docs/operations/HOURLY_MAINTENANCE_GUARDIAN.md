# GGE Hourly Maintenance Guardian

## Schedule

GitHub Actions runs this workflow at 17 minutes past every UTC hour. It can also be started manually from the Actions tab. Scheduled workflows execute from the repository default branch, so hourly execution starts only after this reviewed change is merged into that branch and Actions are enabled.

## Checks

1. Install Python development dependencies from project metadata.
2. Run the full pytest suite and Ruff lint checks.
3. Run pip-audit against the installed Python environment.
4. Validate the development Docker Compose configuration.
5. Build the API container and perform an HTTP smoke test against /health.
6. Read recent GitHub Actions runs and deployment records. Failed workflows and failed deployment statuses are tracked in deduplicated GitHub issues.
7. Read unchecked Markdown tasks in docs/ROADMAP.md and maintain one backlog-review issue.

The workflow writes a report to the GitHub Actions job summary. GitHub issue creation/update requires the workflow issues: write permission. If repository policy disables that permission, the report records the tracking limitation.

## Boundaries

- Deployment monitoring reads GitHub deployment metadata only. It does not probe an external production endpoint; a missing deployment record is not proof of service health.
- Docker build and /health smoke testing do not establish production readiness. On the current default branch, the container is not yet the hardened Phase 1 candidate.
- Roadmap checkboxes are backlog candidates, not confirmed defects. Verify each item against current code, tests and open pull requests before implementation.
- The workflow does not edit application source, auto-merge pull requests, deploy, roll back, alter secrets, modify permissions or run destructive migrations.
- A GitHub Actions runner executes deterministic tests and audits; it is not an autonomous AI software engineer. Semantic bug fixes and feature implementation require a coding agent or engineer working on a dedicated branch with regression tests and a reviewable pull request.
- Phase 1 remains first. Phase 2 identity and tenant security must not begin until the Phase 1 acceptance gate has passed.

## Operation

Keep GitHub Actions enabled and review generated audit issues and job summaries. Any remediation must use an isolated feature branch and pull request. A green hourly run is not a penetration test, external deployment verification or production release approval.
