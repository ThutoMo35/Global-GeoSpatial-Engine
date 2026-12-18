# GGE Planetary, Environmental and Biohazard Intelligence

## Scope
This extension adds a shared observation-ledger workflow for geomagnetic, environmental and biohazard observations; a NOAA SWPC planetary K-index on-demand adapter; trend/outlier screening; transparent co-occurrence summaries; relative-risk screening; and internal alert guardrails.

It is an intelligence and decision-support layer, not a replacement for national meteorological, geological, environmental, veterinary or public-health authorities.

## APIs
- `GET /api/v1/planetary-health/catalogue`: source registry, influential environmental factors, biohazard domains, status and prohibited automations.
- `GET /api/v1/planetary-health/geomagnetic/noaa-kp`: fetch NOAA SWPC planetary K-index and ingest available observations into the existing shared data workspace.
- `POST /api/v1/planetary-health/observations/ingest`: validate and ingest time-stamped geomagnetic, environmental or biohazard numeric observations.
- `GET /api/v1/planetary-health/observations`: retrieve ledger observations.
- `POST /api/v1/planetary-health/trends/analyse`: grouped descriptive trend and robust modified-Z outlier screening.
- `POST /api/v1/planetary-health/signals/combinations`: transparent factor/status co-occurrence counts.
- `POST /api/v1/planetary-health/risk/relative-safety`: weighted screening score from seven hazard dimensions.
- `POST /api/v1/planetary-health/alerts/guardrail-review`: internal evidence-readiness triage; never issues an official warning.

## Earth magnetic field: important scientific distinction
NOAA SWPC planetary Kp is a global geomagnetic-activity index, not a local measurement of magnetic-field vector components. WMM2025 is registered as the reference main-field model (valid 2025–2029); local declination, inclination and intensity calculation is not yet implemented in this extension. INTERMAGNET ground observatory measurements and NOAA/NCEI geomagnetic archives are registered as acquisition targets but direct station ingestion is not yet implemented. Solar wind, Dst, interplanetary Bz and solar-event feeds are future adapters. Do not infer earthquakes, volcanic eruptions or other geophysical disasters from magnetic anomalies.

## Environmental factors
The registry covers hydrometeorology, terrain/geology, ecology/land cover, air-water-soil quality, space weather, infrastructure and human exposure. A hazard model must use factors that are physically relevant to that hazard. Space-weather variables are relevant to satellite, GNSS, radio, aviation and power-grid operations; they are not a general-purpose natural-disaster predictor.

## Biohazard intelligence
Domains include human infectious disease, vector-borne disease, zoonoses, food/waterborne hazards and plant/agricultural health. The system accepts appropriately authorised, aggregated observations and retains source/time/location identifiers and quality status. WHO EIOS is listed as governed/restricted access, not scraped or represented as a public API. WHO GISRS and national surveillance feeds require authorised pathways. WOAH WAHIS and FAO EMPRES-i are registered as official animal-health evidence sources. Environmental suitability is not disease confirmation.

## Relative safe-zone screening
The score is a transparent weighted composite of flood, heat, fire, landslide, air-quality, biohazard and industrial risk inputs. Each input is a normalised screening value from 0 to 1. At least 70% of dimensions must be supplied before a label is returned. The label is `lower_modelled_risk`, `moderate_modelled_risk`, `elevated_modelled_risk` or `high_modelled_risk`; it never means safe or risk-free. Current implementation does not yet derive spatial raster zones or evacuation routes. Operational safe-area mapping requires local validated hazard, exposure, vulnerability, infrastructure, accessibility and authoritative warning layers.

## Learning, trends and combinatorics
Trend analysis uses time ordering, median, median absolute deviation, modified-Z outlier screening and an ordinary-least-squares slope per observation index. It is descriptive, not causal or time-normalised forecasting. The combinations endpoint counts observed domain/factor/status co-occurrences; it does not infer causal pathways. A future model-learning stage must use versioned datasets, train/validation/test separation, spatial and temporal holdouts, calibration, independent hindcasting, drift monitoring and rollback.

## Guardrails
- No individual health data or re-identification.
- No automatic diagnosis, treatment, outbreak declaration, evacuation, quarantine or emergency dispatch.
- No public alert from an AI score alone. Competent authorities retain warning authority.
- Biohazard alerts require source validation, independent corroboration and laboratory/authority confirmation as appropriate.
- Missing or stale data reduce confidence; no silent imputation for high-consequence decisions.
- Preserve source, retrieval time, observation time, units, quality flags, transformations and model version.
- Rate-limit external requests, bound response sizes and timeouts, validate schemas, and reject arbitrary user-supplied fetch URLs.
- Do not label a place absolutely safe.

## Source status
Integrated: NOAA SWPC planetary K-index on-demand query and INTERMAGNET BGS HAPI station-vector ingestion (IAGA station code, bounded time window, minute/second cadence, quality selector). Existing GGE weather/environmental connectors remain reused. Catalogued only: WMM2025 local field computation, NOAA full geomagnetic archives, NASA DONKI, WHO EIOS, WHO GHO/GISRS, WOAH WAHIS, FAO EMPRES-i, CDC wastewater and Copernicus hazard products. Catalogued does not mean acquired, licensed, validated or operationally connected.

## Limitations and next engineering gates
This commit does not implement WMM coefficient evaluation, Dst/solar-wind adapters, global bio-surveillance API harvesting, spatial safe-zone raster generation, route-aware evacuation planning, or calibrated hazard-specific predictive models. Those require individual adapter contracts, licences, data-quality tests, local authority validation and operational monitoring.
