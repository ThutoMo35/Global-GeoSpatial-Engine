# GGE Developer / SDK Mode, MCP and Evidence Governance

Copyright © 2026 ACM Studios Botswana. All Rights Reserved.

## Purpose

Provide a controlled developer surface for extending GGE without weakening production safeguards. SDK mode is a developer capability set, not an unrestricted execution mode. MCP exposes explicitly allow-listed GGE tools to compatible AI clients.

## Developer mode

- Local development and test environments only by default.
- No arbitrary shell execution, arbitrary Python evaluation, dynamic code loading, or unreviewed plugin execution.
- Feature registry, capability declarations, typed input/output schemas, versioned interfaces and deprecation policy.
- Deterministic service functions remain authoritative for geometry, statistics, transformations and scientific calculations.
- Changes require unit tests, integration tests, static checks, dependency/security review and independent verification.
- Production promotion requires reviewed release, configuration hardening, authentication/authorisation, audit logging and rollback plan.

## SDK surface

Initial SDK services:
- Platform capability manifest and capacity profile.
- Evidence-linked claim assessment and abstention.
- Bounded permutations, combinations and full-factorial designs.
- Linear least-squares scenario extrapolation with explicit out-of-range flags.

The initial extrapolation is deliberately simple. It is not a general forecasting system and does not calculate prediction intervals, causal effects, seasonality, spatial dependence or uncertainty bounds. Use domain-appropriate models and validation before decision use.

## MCP server

Optional package: `mcp>=1.2,<2`; launch with `python -m app.mcp_server`. Transport: stdio. Tools are read/compute-only. No file-system, shell, vehicle-control, database-write or remote side-effect tools are exposed. MCP clients should run the server with least privilege and only connect to trusted clients. Add authentication and a reviewed network transport before any remote deployment.

MCP is an interoperability protocol; making GGE an MCP server does not automatically make every GGE service an MCP tool. Only the explicitly registered tools are exposed.

## Evidence-first / anti-hallucination policy

An absolute guarantee of zero hallucinations is not technically achievable for probabilistic AI systems. GGE therefore implements a fail-closed target:
1. Separate observed, sourced, derived, modelled, simulated, inferred and unknown information.
2. Every externally factual claim in a publishable report must carry source identity, retrieval/version date, method and applicable spatial/temporal scope.
3. Unsupported claims are withheld or explicitly labelled unknown; do not fill gaps with plausible text.
4. Conflicting sources are surfaced; unresolved material conflict triggers abstention.
5. Predictions require named model, training/validation period, inputs, units, assumptions, uncertainty and extrapolation flag.
6. Synthetic data is marked synthetic and never represented as field observation.
7. Human review is mandatory for high-impact environmental, engineering, legal, health, safety and navigation decisions.
8. Confidence values are not truth probabilities unless empirically calibrated for the relevant task.
9. Citations prove traceability, not source correctness. Source authenticity, quality, bias, licensing and freshness still require checks.

## Iterations, permutations and combinatorics

Use exact counts before enumeration. Bound result count, memory, runtime and dimensions. Prefer sampling or optimisation for large search spaces; do not materialise factorially growing spaces. Store random seed, sampling method and parameters when stochastic methods are later added. Distinguish exhaustive search from sampled exploration.

## Capacity controls

The initial profile declares request bytes, upload bytes, batch records, combinatoric result count, raster pixels, concurrent jobs, job runtime, memory, context tokens, agent steps, tool calls, retries, extrapolation horizon, spatial feature count and request rate.

These are conservative software guardrails, not tested hardware capacity. Actual maximum capacity depends on CPU, RAM, GPU/VRAM, disk, network, database, workload and concurrency. Increase limits only after representative load/stress tests and resource monitoring.

## Verification and release gates

- Unit and property-based tests for edge cases and bounds.
- Deterministic reproducibility checks.
- CRS/units/provenance validation for geospatial computations.
- Prompt-injection and untrusted-document tests for AI integrations.
- MCP schema/transport interoperability tests.
- Load, memory, concurrency and denial-of-service tests.
- Dependency licence and vulnerability scanning.
- Human review of high-impact outputs.
- No claim of production readiness from unit tests alone.
