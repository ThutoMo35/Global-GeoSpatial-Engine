# GGE Research Discovery, Scrutiny and Ecological Theory

## Research discovery and probing
Existing GGE research functionality is retained: safe file readers, algorithm catalogue/execution, provider rights catalogue, research uploads, evidence guard and environmental data catalogues. This addition makes them discoverable through a single research discovery endpoint and adds structured scrutiny/critique.

API:
- GET /api/v1/research/discovery?query=rainfall&domain=climate&source_type=raster
- POST /api/v1/research/scrutinise with {"item":{...}}
- POST /api/v1/research/critique with {"item":{...}}
- Existing /api/v1/research/algorithms, /algorithms/execute, /data-providers remain.

The discovery module searches the checked-in environmental dataset and indicator registries and existing provider catalogue. It returns source metadata, themes, formats, coverage, access and rights caveats. It does not fetch remote URLs or mark providers live. Remote probing should be implemented only through source-specific adapters with SSRF protections, domain allowlists, bounded timeouts/bytes, auth handling and licence checks.

## Scrutiny and critique
The scrutiniser checks title/abstract/method completeness, source locators and DOI syntax, dataset provenance, reproducibility, uncertainty, validation, bias and consistency between causal language and study design. The critique adds critical questions about spatial/temporal autocorrelation, pseudoreplication, confounding, scale, uncertainty, alternative explanations, independent validation and reproducibility.

This is a first-pass heuristic review assistant, not automated peer review. It does not resolve DOIs, fetch or read papers, verify source truth, recalculate published statistics or establish causal validity. A valid-looking DOI is not proof that the DOI exists. The score is a transparent completeness heuristic, not a probability or scientific quality rating.

## Ecological concepts and theories
The ecology catalogue distinguishes physical laws, ecological principles, theories, empirical relationships, hypotheses, frameworks and mathematical models. It includes Liebig's minimum, Shelford tolerance, competitive exclusion, niche theory, island biogeography, metapopulation theory, species-area relationship, logistic/exponential growth, Lotka-Volterra predator-prey dynamics, trophic cascades, energy transfer, succession, intermediate disturbance, resilience/regime shifts, source-sink dynamics, ecological stoichiometry, mass/energy conservation, biodiversity-stability and landscape connectivity.

API:
- GET /api/v1/ecology/concepts
- POST /api/v1/ecology/models/apply with model_id and values.
Executable models currently return instantaneous derivatives for logistic growth, exponential growth and basic Lotka-Volterra predator-prey equations. They do not integrate trajectories or calibrate parameters. All other entries are reference-only.

## Scientific safeguards
- Do not call ecological hypotheses universally true laws.
- Do not apply the 10% trophic transfer rule as a fixed constant.
- Do not equate structural habitat connectivity with observed movement.
- Do not infer population viability from occurrence records alone.
- Do not equate species richness with ecosystem health.
- Distinguish correlation, mechanism and causal evidence.
- Record spatial/temporal scale, boundary conditions, parameter uncertainty, sampling effort, detection probability and model assumptions.


## Scholarly discovery sources
The discovery registry is in [research_sources.json](../catalog/research_sources.json). It includes Crossref, OpenAlex, Semantic Scholar, PubMed/NCBI, Europe PMC, DOAJ, OpenAIRE, DataCite, Zenodo, OSF, arXiv, bioRxiv/medRxiv, GBIF literature, Scopus and Web of Science. Scopus and Web of Science are marked as subscription-entitlement services; no access is implied.

## Existing research probe
- POST /api/v1/research/probe with an item containing supplied metadata, sections/full_text, references, claims and optional claim_evidence links.
- The probe reports which article sections are present, missing sections, claim/reference/passage link gaps and the scrutiny/critique findings.
- A passage link is only a candidate traceability link. It is not semantic verification that the passage supports the claim.
- The endpoint does not fetch remote URLs or resolve DOIs. The next adapter stage must use provider-specific APIs and permitted open-access routes with SSRF controls, allowlists, byte/time limits and access-right checks.
