# Global GeoSpatial Engine (GGE)

**A global, modular geospatial intelligence and decision-support platform.**

Copyright © 2026 ACM Studios Botswana. All Rights Reserved.

GGE brings geospatial data, environmental science, spatial analysis, engineering calculations, research evidence and AI-assisted workflows into one auditable platform. Botswana is the initial reference profile; country configuration and language are independent for global expansion.

> **Current status: GGE 0.7 development branch.** Includes the scientific execution/research core, bounded environmental sample intake, provider and device capability catalogues, compatibility assessment, and bounded GPX 1.1 / KML 2.2 / RFC 7946 GeoJSON exchange. Production-trained AI, live global data ingestion, authenticated multi-user research workflows, offline routing, receiver-specific GNSS/RTK integrations, Android Auto/AAOS applications, CarPlay entitlement and production hardening remain gated.

## Minimal operator interface
The default dashboard must stay operational, not academic. It should expose only: System status, Start/Resume, Upload/Import, Open Map/Workspace, Generate/Export Report, and actionable Alerts. Statistical tests, model orchestration, outlier screening, gap analysis, provenance and verification run behind the scenes. Detailed diagnostics appear only in authorised drill-downs.

## Connector and CBNRM design\nSee [CONNECTIVITY_AND_BOTSWANA_CBNRM.md](docs/CONNECTIVITY_AND_BOTSWANA_CBNRM.md) for protocols, security rules, community data governance and local domain schema.\n\n## Operator dashboard\nA minimal same-origin dashboard is served at the application root. It displays backend health, uploads supported files and opens the country catalogue. It deliberately hides model and statistical internals.\n\n## Data and drivers\nThe provider candidates are listed in [catalog/providers.json](catalog/providers.json); driver and secret-reference definitions are in [config/drivers.json](config/drivers.json). All connectors are disabled until credentials, licence and service terms are checked. A catalogue entry does not mean a live connection.\n\n## Current API
- GET /health
- GET /api/v1/info
- GET /api/v1/countries
- POST /api/v1/spatial/summary
- POST /api/v1/documents/upload
- GET /api/v1/documents/{document_id}/synthesis

Document intake accepts UTF-8 TXT, MD, CSV and JSON up to 10 MiB. It is a quarantined MVP feature; authentication, tenant ownership, malware scanning, encrypted storage, retention and deletion controls are required before production exposure.

## Research discovery and ecological theory
- Scholarly source catalogue: `catalog/research_sources.json` (Crossref, OpenAlex, Semantic Scholar, PubMed, Europe PMC, DOAJ, OpenAIRE, DataCite, Zenodo, OSF, arXiv, bioRxiv/medRxiv, GBIF literature, Scopus and Web of Science).
- Research discovery: `GET /api/v1/research/discovery`.
- Existing research probing, scrutiny and critique: `POST /api/v1/research/probe`, `/scrutinise`, `/critique`.
- Ecological concepts and model catalogue: `GET /api/v1/ecology/concepts`; limited model calculations: `POST /api/v1/ecology/models/apply`.
- See [Research Discovery, Scrutiny and Ecological Theory](docs/RESEARCH_DISCOVERY_AND_ECOLOGICAL_THEORY.md).

## Environmental intelligence and data hub
- Cross-domain measurement registry: `catalog/environmental_indicators.json`.
- Global and Botswana environmental raster/vector/digital map source catalogue: `catalog/environmental_datasets.json`.
- API: `GET /api/v1/environmental-indicators/catalogue` and `POST /api/v1/environmental-indicators/calculate`.
- First deterministic calculations include NDVI, EVI, NDMI, NBR, NDWI/MNDWI, SAVI, rainfall anomaly/percent-normal, aridity ratio, temperature anomaly, soil texture balance, major-ion charge-balance error and Shannon diversity.
- The broader registry is a roadmap. Not all indicators are implemented; raster/NetCDF pixel-value analysis and bulk data lake ingestion remain separate engineering gates.
- See [Environmental Intelligence and Data Hub](docs/ENVIRONMENTAL_INTELLIGENCE_AND_DATA_HUB.md).

## Interactive analytics and data quality
- Deterministic table profiler for missingness, distinct values, entropy, numeric distributions, quartiles, standard deviation, MAD outlier flags and exact duplicate rows.
- REST endpoint `POST /api/v1/analytics/profile` and MCP tool `gge_profile_table`.
- Interactive dashboard panels for provider discovery, archaeological search, Java runtime status, tabular profiling and quarantined uploads.
- Outliers are flagged, never automatically removed; algorithm limitations and data provenance remain explicit.

## Pollution and public-health intelligence\n- OpenAQ v3 and WHO GHO read-only adapter contracts; WHO Ambient Air Quality Database V8 is catalogued for versioned download ingestion, not represented as a real-time API.\n- MCP tools: `gge_environmental_health_providers`, `gge_pollution_search`, `gge_health_indicator`, `gge_scenario_probability`.\n- Triangular Monte Carlo threshold-exceedance analytics returns best/central/worst input assumptions, seeded reproducibility, simulated quantiles and conditional probability. It is not an epidemiological forecast.\n- Health indicators are aggregate; preserve definitions, denominators, age/sex dimensions, country and period. No patient-level data.\n- OpenAQ API key is read from `OPENAQ_API_KEY`; never put secrets in URLs, source code or MCP arguments.\n- Pollution source coverage and licence vary; validate sensors, units, timestamps, flags, spatial representativeness and source terms.\n\n## SDG, environment, legal and Earth intelligence\n- UNSD SDG API goal hierarchy and country/indicator observations (Botswana M49 code 72).\n- Open-Meteo coordinate forecast, Macrostrat v2 regional geology, USGS water API (US-only).\n- ERA5/CDS, CHIRPS v3 and HydroSHEDS/HydroRIVERS registered as dataset/download integrations, not falsely advertised as live station APIs.\n- Environmental aspect register and Botswana/international environmental legal instrument index. Legal index is not compliance advice; verify consolidated text, treaty status and applicability.\n- Pattern analysis: rolling means, z-score anomaly flags and CUSUM shift signals.\n\n## Interoperability and Botswana CBNRM\n- Connector registry supports contracts for REST/OpenAPI, OGC API Features/EDR/Processes, STAC, WMS/WFS/WMTS, SensorThings, MCP, webhooks, databases and geospatial file exchange.\n- Candidate integrations: QGIS, GeoServer, ArcGIS, PostGIS, DuckDB, STAC catalogues, sensor platforms, LIMS, ERP/CRM, mobile field apps and workflow engines. They are not live-connected until configured and tested.\n- Botswana CBNRM profile reflects the CBNRM Act 2025 legal anchor, 2007 policy reference, community governance, WMA/CHA, natural resource plans, benefit sharing and community safeguards.\n- API: `/api/v1/connectivity/catalogue`, `/api/v1/connectivity/validate`, `/api/v1/cbnrm/catalogue`, `/api/v1/cbnrm/screen`.\n- MCP: `gge_connectivity_catalogue`, `gge_validate_connector`, `gge_botswana_cbnrm_catalogue`, `gge_botswana_cbnrm_screen`.\n\n## Archaeology and cultural heritage\n- Read-only Open Context API search with GeoJSON-LD/JSON-LD, WGS84 bounding-box and BCE/CE chronology filters.\n- Europeana Search API adapter requiring EUROPEANA_API_KEY in the X-Api-Key header.\n- ARIADNE and tDAR catalogue entries; no unverified machine API claims.\n- MCP tools expose provider discovery and bounded read-only archaeology search.\n- Preserve record-level rights, provenance and coordinate uncertainty; protect sensitive heritage locations.\n\n## Optional Java runtime\nThe Python core does not require Java. GGE can detect a Java runtime; use a supported JRE only for selected JVM-based GIS/ETL tools. See docs/JAVA_RUNTIME.md.\n\n## Backend analytical foundations
- MAD modified z-score and IQR outlier screening; flags never auto-delete records.
- Virgin, grey, knowledge and data-gap classification; gap filling must be labelled and traceable, never fabricated as observed data.
- Numeric data validation and rejected-record reporting.
- Cronbach's alpha on complete questionnaire cases.
- Welch t-test, paired t-test, Mann–Whitney U and Kruskal–Wallis helpers (SciPy).
- AI outputs remain advisory; deterministic policy remains the security authority.

These are foundations, not a complete data verification system. Every source needs provenance, licence, time, CRS, units, physical/domain checks, independent comparison and recorded review. Statistical significance does not prove causality or practical importance.

## Quick start
Python 3.11 or newer:
```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
uvicorn app.main:app --reload
pytest
```

## Documentation
Start at [Documentation Index](docs/README.md), including [Data Quality and Statistics](docs/DATA_QUALITY_AND_STATISTICS.md), [AI Orchestra](docs/AI_ORCHESTRA.md), [Dynamic Vector Security](docs/SECURITY_DYNAMIC_VECTOR.md), and [Document and Voice Design](docs/DOCUMENTS_AND_VOICE.md). Legal documents are draft templates, not legal advice or approved contracts.

## Design principles
- Deterministic calculations before AI interpretation.
- Preserve raw observations; never silently overwrite, delete, or impute.
- Every dataset carries source, licence, date, CRS, units, quality and lineage metadata.
- Missing, stale, synthetic or uncertain data must be visible—not fabricated.
- WGS84 (EPSG:4326) is the exchange default; metric calculations require an appropriate projected CRS.
- Human review is required for consequential environmental, planning and engineering decisions.
- Synthetic fixtures are tests only, never measured evidence.

GGE is decision support, not professional certification. Protect sensitive species coordinates and personal/household data. Third-party datasets, imagery, models and services retain their own licences and terms.

See [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md), [Roadmap](docs/ROADMAP.md) and [Apache-2.0 licence](LICENSE).


## Fluid mechanics and Navier–Stokes reference
GGE 0.6.1 includes incompressible and compressible continuity/momentum equations, Newtonian stress, total energy and Fourier heat conduction, plus Reynolds/Froude/Weber/Peclet/CFL references. A bounded dimensionless-group calculator and 2D central-difference divergence diagnostic are exposed at `/api/v1/fluid-dynamics/formulae`, `/api/v1/fluid-dynamics/dimensionless` and `/api/v1/fluid-dynamics/continuity-check-2d`. These are equation references and diagnostics, not a CFD solver. See the fluid dynamics service docstring and tests for scope and limits.


## Geoscience and re-engineering cycle (0.6.2)
Added equation references and bounded screening calculations for plate kinematics, seismic moment, crustal stress/strain, surface-water continuity and catchment balances, open-channel flow, Darcy groundwater flow, transmissivity, storativity, confined aquifer flow and surface-groundwater exchange. Hypotheses are explicitly labelled and include tests and falsification criteria. API routes are under `/api/v1/geoscience`; MCP tools expose formulae, hypotheses and selected calculators. The gated re-engineering workflow is exposed at `/api/v1/reengineering/cycle`. It produces a repair plan and evidence gates; it does not autonomously edit, merge or deploy code.


## Scientific processes, device discovery and data ingestion (0.6.3)
- Scientific process catalogue: intake/provenance, QA/QC, harmonisation, derivation, analysis, independent validation and reproducible publication.
- Observation screening validates timestamp timezone, variable, numeric finite values, units, device identity and WGS84 coordinates; duplicates and invalid rows are quarantined, never silently deleted.
- POST `/api/v1/science/observations/ingest` stores the original JSON batch in a quarantine directory with SHA-256 provenance and a screening report. POST `/api/v1/science/observations/screen` and `/summary` provide validation and descriptive statistics.
- GET `/api/v1/devices/discover` passively enumerates locally visible Linux USB/serial and macOS serial devices. It does not open, pair or command devices and does not scan networks. GET `/api/v1/devices/policy` describes the safe connection requirements.
- Network sensors, Bluetooth pairing and vendor-specific drivers require explicit configuration, allowlisting, device trust, authentication and integration tests. No live external devices are claimed connected. Production ingestion requires authentication, malware controls, encryption, retention/deletion governance and a trusted-data promotion process.


## Temporal maps, ecological research and feasibility (0.6.4)
- Time-aware append-only GeoJSON feature storage in SQLite. POST `/api/v1/maps/layers/{layer}/features` accepts historical or current features with a source and `properties.observed_at` (ISO-8601 with timezone). GET `/api/v1/maps/layers/{layer}/features` returns an interval or an as-of snapshot. Historical versions are retained; no overwrite is performed. Configure `GGE_SPATIAL_HISTORY_DB` for persistent storage location and back up the database.
- Ecology: GET `/api/v1/ecology/processes`; POST `/api/v1/ecology/diversity` calculates Shannon, Simpson and Pielou metrics from abundance counts. Survey effort, detectability, season and taxonomy must be considered before ecological interpretation.
- Feasibility: POST `/api/v1/ecology/feasibility` evaluates user-supplied weighted criteria and evidence. Low evidence coverage returns `insufficient_evidence`; outputs are preliminary decision support, not bankable feasibility, EIA approval, legal advice or engineering certification.
- MCP tools expose ecological catalogue, diversity indices, feasibility screening and temporal map queries. A GIS frontend can request these GeoJSON snapshots and intervals for time sliders and historical playback; full interactive map UI and large-scale PostGIS/raster-tile infrastructure remain future work.


## Data manipulation (0.6.5)
- POST `/api/v1/data/transform` runs up to 30 allowlisted transformations over up to 10,000 JSON records: select, rename, filter, derive arithmetic columns, sort, deduplicate, explicit fill/drop nulls, and grouped count/sum/mean/min/max.
- Transformations execute in order, return a step log and new records, and do not mutate the supplied source records. No Python, SQL, shell or arbitrary expression evaluation is accepted.
- Missing-value handling must be explicit. Numeric derivations reject non-finite values and division by zero. This is an in-memory JSON table engine; large datasets, raster algebra, full vector overlay/editing, CRS reprojection and durable transformation history require separate workflows.


CI note: pull-request checks execute the full pytest suite followed by Ruff linting; a failed checkout is an infrastructure/ref-resolution failure, not a test result.


## End-to-end system workflow (0.6.6; linear and dynamic)

GGE includes a persistent, evidence-gated project workflow that coordinates the scientific lifecycle:

1. Project intake and scope definition.
2. Data acquisition and original-source retention.
3. Provenance, validation and QA/QC.
4. Schema, unit, CRS and temporal harmonisation.
5. Spatial and scientific analysis using selected GGE services.
6. Independent validation of methods, assumptions and uncertainty.
7. Human review and explicit approval.
8. Versioned reporting and publication.
9. Archival of reproducible inputs, outputs and audit history.

The workflow engine supports two modes: linear mode follows a fixed sequence; dynamic mode follows a validated directed acyclic graph (DAG) and requires an explicit operator choice at branch points. Custom dynamic definitions provide a start stage and stage objects with id, name, purpose and allowed next stage IDs. Cycles, unknown transitions and malformed graphs are rejected. Every selected route is written to the audit log. API create requests accept mode=linear or mode=dynamic and an optional definition; advance requests accept next_stage when a branch has multiple choices. The workflow state machine persists runs in SQLite (GGE_WORKFLOW_DB, default var/workflows.sqlite3). API: GET /api/v1/workflow/catalogue, POST /api/v1/workflow/runs, GET /api/v1/workflow/runs/{run_id}, and POST /api/v1/workflow/runs/{run_id}/advance. Each stage requires evidence; the human-review stage requires approved=true before publication can proceed. MCP exposes the workflow catalogue as gge_system_workflow_catalogue.

The workflow records evidence references supplied by the operator; it does not independently verify that referenced artefacts are truthful, execute provider acquisition automatically, or grant legal/engineering certification. API authentication and role-based reviewer identity are still required before exposing workflow operations to untrusted networks.

## Soil testing and water composition ingestion

GGE accepts structured laboratory sample batches through:
- `GET /api/v1/science/soil-tests/catalogue`
- `POST /api/v1/science/soil-tests/ingest`
- `GET /api/v1/science/water-composition/catalogue`
- `POST /api/v1/science/water-composition/ingest`

Each sample carries sample identity, collection time, coordinates and matrix-specific metadata. Each result carries an analyte, numeric result and reported unit, with optional method, detection limit, qualifier and uncertainty metadata. Soil examples include pH, electrical conductivity, organic carbon, nutrients, texture, bulk density, salinity and trace metals. Water examples include pH, conductivity, TDS, alkalinity, hardness, major ions, nutrients and selected trace metals.

Batches are screened for required metadata, coordinate ranges, numeric values, units, missing fields and duplicate sample IDs, then the exact original JSON batch is SHA-256 hashed and retained in matrix-specific quarantine folders under `GGE_INGEST_DIR`. Accepted means intake-complete, not scientifically validated or safe/compliant. Reported units are not converted. The platform does not infer drinking-water or soil standards, lab accreditation, calibration or regulatory compliance. Raw and quarantined records require controlled access and backup.


## Scientific knowledge and environmental sample analysis

GGE includes a searchable scientific knowledge index at:
- `GET /api/v1/knowledge/catalogue`
- `GET /api/v1/knowledge/search?q=Darcy&domain=hydrogeology`

The index distinguishes theories, laws, principles, criteria, models, concepts and assessment frameworks. Initial coverage includes plate tectonics, stratigraphic principles, isostasy, earthquake mechanics, geomorphology, Darcy flow, aquifer models, catchment water balances, ecosystem theory, succession, biodiversity, resilience, ecosystem services, DPSIR, source-pathway-receptor, EIA mitigation hierarchy, cumulative effects, soil formation, eutrophication, drought propagation and environmental flows. Entries include definitions, equations/variables where applicable, uses and limitations. They are educational reference entries, not evidence that a theory applies at a specific site.

Soil and water sample analysis endpoints:
- `POST /api/v1/science/soil-tests/derived`: texture fraction balance and exchangeable sodium percentage (ESP) when compatible analytes and units are present.
- `POST /api/v1/science/water-composition/derived`: total hardness as CaCO3, sodium adsorption ratio (SAR), and ionic charge-balance error when compatible major-ion results are reported in mg/L.

These are transparent screening calculations, not soil textural classification, irrigation approval, drinking-water safety determinations or regulatory compliance. Original reported values are never changed. Unsupported or incompatible units are not silently converted.


## Executable scientific computing, data rights and research intake

### Executable algorithms and mathematics

- `GET /api/v1/research/algorithms` lists deterministic registered calculations, input units, outputs and assumptions.
- `POST /api/v1/research/algorithms/execute` executes only an allowlisted algorithm ID and structured JSON parameters.
- Initial executable methods: Darcy flow, catchment water balance, Reynolds/Froude/Weber/thermal Peclet groups, Shannon/Simpson/Pielou diversity indices, and median/MAD outlier screening.
- No arbitrary formula strings, Python, SQL, shell or uploaded code are evaluated.
- Theorems, proofs and equations in the knowledge catalogue remain reference-only unless a tested numerical implementation is registered. A theorem is not automatically a numerical algorithm; a numerical implementation needs domain assumptions, units, boundary conditions, numerical method, validation and uncertainty analysis.

### Land, marine and atmospheric sources

- `GET /api/v1/research/data-providers`
- `GET /api/v1/research/data-providers?domain=land`
- `GET /api/v1/research/data-providers?domain=marine`
- `GET /api/v1/research/data-providers?domain=atmosphere`

The catalogue covers Copernicus Sentinel, USGS Landsat, NASA Earthdata, ISRIC SoilGrids, GBIF, GEBCO, Copernicus Marine, NOAA/NCEI, Open-Meteo Marine, NASA GES DISC and Copernicus Atmosphere Monitoring Service. It records access mode, data themes, licence notes, attribution and authentication. These entries are discovery metadata, not confirmation of a live connector. Dataset-specific licences take precedence over generic provider statements.

### Research uploads

- `POST /api/v1/research/uploads` accepts multipart uploads of research papers and datasets, including PDF, text, CSV/TSV, JSON/GeoJSON, common GIS raster/vector containers, NetCDF, HDF5, GRIB, Parquet, Excel and Word formats.
- `GET /api/v1/research/uploads/{upload_id}` returns the uploaded file's provenance manifest.

Uploads are limited to 100 MiB, stored as original bytes in quarantine, and hashed with SHA-256. The user can supply title, authors, source, DOI, declared licence, collection date, CRS, keywords and notes. Declared rights are unverified until checked. This intake does not yet parse PDF/Office files, inspect GIS/NetCDF content, extract archives, OCR, run code, validate scientific results or promote data to trusted stores. Do not upload confidential or sensitive research data until access control, retention and deletion policies are configured.

### Software and data licensing

GGE source code is declared Apache-2.0 in `pyproject.toml` and includes the Apache 2.0 licence text. This does not grant rights to third-party datasets, APIs, trademarks, software or scientific publications. Provider-specific licence, attribution, commercial-use, redistribution, rate-limit and authentication obligations must be checked and recorded per dataset/version. No third-party algorithm or dataset is assumed to be licence-free merely because its formula or API is publicly documented.


## Scientific Execution and Research Core (0.7)

### Scientific mathematics and numerical methods

The execution core is exposed under `/api/v1/research/scientific-core`:

- `GET /catalogue`: unit definitions and theorem/numerical-method registry.
- `POST /units/convert`: SI-based dimensional compatibility and conversion.
- `POST /symbolic/simplify`: optional SymPy symbolic simplification.
- `POST /integrate`: composite trapezoidal integration of allowlisted arithmetic expressions.
- `POST /differentiate`: second-order central finite differences.
- `POST /ode/rk4`: classical fourth-order Runge–Kutta for a scalar RHS and vector initial state.
- `POST /pde/heat-1d`: explicit 1D heat-equation FTCS solver with Fourier-number stability gate.
- `POST /optimise/golden-section`: bounded one-dimensional unimodal minimisation.
- `POST /matrix/multiply`: dense matrix multiplication.
- `POST /validation/uncertainty`: seeded Monte Carlo uncertainty propagation.
- `POST /validation/sensitivity`: finite-difference parameter sensitivity.
- `GET /reproducibility`: canonical parameter/source manifest and SHA-256.

The arithmetic expression evaluator uses an AST allowlist; it does not call Python eval/exec. Inputs to numerical methods must be supplied in consistent units. The unit catalogue currently provides a deliberately bounded set of common SI and environmental units, not a complete replacement for UCUM. Symbolic processing requires the `symbolic` extra.

### Theorem and algorithm registry

`scientific_core.method_registry()` associates numerical methods with test names. Methods are labelled executable or reference-only. Gauss divergence, Stokes and Buckingham Pi are reference-only until domain-specific numerical implementations, proof/assumption records and validation tests are complete. Theorems are not interchangeable with solvers.

### Research readers

`GET /api/v1/research/uploads/{upload_id}/read` reads quarantined uploads using format-specific readers:
- PDF: pypdf text extraction.
- CSV/TSV and JSON/GeoJSON: Python standard library.
- NetCDF: xarray (with NetCDF backend).
- GeoTIFF: rasterio.
- GeoPackage and shapefile: GeoPandas/pyogrio.
- XLS/XLSX: pandas with openpyxl/xlrd.

Install only the needed optional groups, or `pip install -e '.[research]'`. Reader dependencies are optional to keep the base GGE installation lean. Reads are bounded; GIS/raster previews expose metadata and bounded previews rather than loading arbitrary full datasets into API responses. Shapefiles require their associated sidecar files; package them as a supported archive only after a safe archive reader is implemented.

### Live data connectors and licence controls

- `GET /api/v1/research/connectors`
- `POST /api/v1/research/connectors/{connector_id}/fetch`

Fixed-endpoint HTTP adapters are provided for Open-Meteo weather, Open-Meteo marine, GBIF occurrence search and NASA CMR granule search. User-supplied URLs are never fetched. The connectors attach retrieval timestamps, request parameters, response SHA-256 and attribution/licence metadata.

Open-Meteo's free API is blocked for commercial-purpose requests; use its commercial plan/permission. GBIF and NASA records require collection/record-level licence review. A declared licence is provenance supplied by the caller, not independent verification. Do not redistribute data or use it commercially until the dataset's actual licence and provider terms have been checked. Other catalogued providers remain catalogue-only until their dedicated adapters and product-level rights checks are implemented.

### Scientific validation boundaries

Monte Carlo results depend on the selected input distributions and model; the current implementation uses independent normal inputs and reports the seed. Sensitivity is a local finite-difference estimate. The heat solver is a simple explicit 1D constant-diffusivity model with fixed Dirichlet boundaries; it is not a general CFD or geophysical PDE solver. RK4 is fixed-step and does not provide adaptive error control. Golden-section optimisation assumes a unimodal objective on the interval. Matrix operations currently cover dense multiplication, not a sparse linear algebra suite.

### Security and deployment

Research upload and read APIs are not yet a multi-user secure research workspace. Before public deployment, add authentication/authorization, quotas, malware scanning, retention/deletion controls, private object storage, audit access logs, outbound network policy and connector-specific rate limits. Provider connectors use fixed hosts and do not accept arbitrary URLs, but production deployments should additionally configure egress allowlists and secret management.


## Navigation file exchange

The development branch exposes `POST /api/v1/navigation/exchange/import` and `POST /api/v1/navigation/exchange/export` for bounded GPX 1.1, KML 2.2 and RFC 7946 GeoJSON exchange. It supports Point, LineString and MultiLineString features with size/feature/position limits and rejects XML DTD/entity declarations. Vertical values are preserved with source-format metadata; no silent vertical-datum conversion is performed. This is file exchange only: it does not provide offline maps, route calculation, GNSS receiver access, NMEA/RTCM/NTRIP, vehicle projection or CAN/OBD control. See [Navigation Exchange Profile](docs/NAVIGATION_EXCHANGE_PROFILE.md).


## Ultra-resolution image generation (GGE 0.8 development)
- Opt-in OpenAI Images API adapter using GPT Image 2.6 Sunburst and Flare.
- Native generation up to 3840px per edge / 8.29 megapixels (4K landscape/portrait).
- 8K canvases (7680x4320, 4320x7680 and 7680x7680) assembled from six or nine overlapping native renders with feather blending.
- Explicit confirmation is required for tiled jobs because each tile is a separate billable provider request. Image generation is disabled by default; set `GGE_IMAGE_GENERATION_ENABLED=true` and provide `OPENAI_API_KEY` through private deployment secrets.
- Provider-backed requests are mocked in CI; no paid API calls are made by the test suite. See [Image Generation](docs/IMAGE_GENERATION.md).


## System health and safe maintenance
- `GET /health/live`, `GET /health`, and `GET /health/ready` provide liveness, status and readiness checks.
- Authenticated diagnostics and bounded maintenance are under `/api/v1/system`; configure `GGE_MAINTENANCE_TOKEN` through deployment secrets.
- Cleanup is preview-only by default and restricted to old files in GGE scratch directories. Python garbage collection is supported; filesystem/database defragmentation is not attempted.
- CI runs on feature-branch pushes and pull requests; static analysis and tests are independent jobs.
- See [System Health, Protection and Maintenance](docs/SYSTEM_OPERATIONS_AND_STABILITY.md).
