# Seismic intelligence and multi-hazard forecasting

## Scope and scientific boundary
GGE now supports on-demand USGS ComCat earthquake-event collection, canonical event storage in the shared data-workspace ledger, catalogue analysis, optional waveform-file quality summaries, and a curated registry of seismic and natural-hazard methods.

Earthquake prediction in the strict sense—specifying the future event's time, location and magnitude—is not currently scientifically achievable. GGE therefore reports observations, empirical statistics, aftershock-model experiments and probabilistic baselines with explicit uncertainty and caveats. It does not issue public alerts or claim operational early-warning capability.

## Data sources and acquisition state
The machine-readable source register is `catalog/seismic_hazard_sources.json`, exposed at `GET /api/v1/hazards/sources`.

- **USGS ComCat FDSN Event API** is integrated for bounded on-demand GeoJSON queries. Explicit UTC time windows and bounded result counts are required; the default event type is earthquake. Event identifiers, coordinates, magnitude scale, origin time, source URL and source label are preserved.
- **USGS GeoJSON feeds** are catalogued for low-latency display but are not an EEW feed.
- **FDSN Station and Dataselect** are catalogued. Waveform formats include miniSEED; direct network waveform retrieval/streaming is not yet implemented.
- **ObsPy** is an optional `seismic` extra. When installed, GGE can analyse uploaded MiniSEED, SAC and SEG-Y files (50 MiB maximum) for trace metadata and raw-count amplitude QC. It does not retain raw waveform bytes. Instrument response correction and calibrated physical units are not inferred.
- **ISC and EMSC** are listed as independent catalogue sources for future reconciliation.
- **GEM v2026.1 and OpenQuake** are catalogued for hazard/risk modelling. GEM product licences vary by asset and use; the source catalogue records this constraint. No GEM raster/vector hazard asset is claimed to be acquired or integrated.

## API
- `GET /api/v1/hazards/models` — seismic methods, multi-hazard models and verification metric catalogue.
- `GET /api/v1/hazards/sources` — source registry with integration/acquisition status.
- `GET /api/v1/hazards/seismic/concepts` — seismic theories and methods.
- `POST /api/v1/hazards/seismic/poll/usgs` — on-demand bounded USGS event query and ingestion.
- `POST /api/v1/hazards/seismic/ingest` — ingest supplied canonical event records.
- `GET /api/v1/hazards/seismic/events` — read stored events from the shared observation ledger.
- `POST /api/v1/hazards/seismic/analyse` — descriptive statistics and exploratory estimates.
- `POST /api/v1/hazards/seismic/aftershock-analysis` — exploratory Omori–Utsu fit.
- `POST /api/v1/hazards/seismic/waveforms/analyse` — optional ObsPy file QC.
- `POST /api/v1/hazards/forecast/verify` — binary probability forecast verification metrics.

## Seismic analysis and metrics
- **Magnitude-frequency relation / Gutenberg–Richter:** estimate `b` using the Aki maximum-likelihood estimator only with at least 20 complete events and homogeneous, documented magnitude-scale metadata. A catalogue completeness magnitude `Mc` is an explicit user-supplied assumption; GGE does not automatically estimate it.
- **Poisson recurrence baseline:** (P(N\geq1)=1-e^{-\lambda T}), using the observed rate above `Mc). This is a stationary catalogue-rate illustration, not a fault-based PSHA, and is withheld if magnitude-scale metadata are mixed or missing.
- **Seismic moment and radiated energy:** empirical magnitude conversions are applied only to recognised Mw-type observations. Other scales need documented conversion.
- **Omori–Utsu aftershock decay:** a simple exploratory binned fit reports (p), (c), productivity scale and a fit proxy only when sample size permits. It is not a calibrated operational forecast; sequence definition, completeness, declustering, spatial window and out-of-sample verification remain required.
- **Waveform QC:** sample count, duration, sampling rate, peak, RMS, peak-to-peak, mean and standard deviation in instrument counts. No phase picking, response correction, magnitude solution, PGA/PGV or event detector is claimed.

## Curated model and theory registry
The registry includes plate tectonics, elastic rebound, Gutenberg–Richter, Aki b-value estimation, Omori–Utsu, ETAS, Poisson recurrence, renewal/Brownian Passage Time, PSHA, DSHA, GMPE families, wave propagation, site response/Vs30, Coulomb stress transfer, liquefaction, earthquake-triggered landslides and tsunamis, fragility/vulnerability and exposure-risk frameworks.

Other hazard families include tsunami, volcanic unrest, riverine/pluvial/coastal flood, drought, tropical cyclone, severe convective storm, wildfire, landslide/debris flow, heatwave, cold wave, coastal erosion, avalanche, sinkhole, dust storm, glacial-lake outburst and compound/cascading hazards. The registry describes methods and metrics; it does not claim all are implemented.

Cross-cutting approaches include Bayesian inference, point processes, renewal and survival models, state-space/Kalman filters, ARIMA/SARIMA, GAMs, random forests, gradient boosting, spatiotemporal deep learning, physics-informed models, ensemble/logic-tree modelling, Monte Carlo, EVT, anomaly/change-point detection, data assimilation, downscaling and nowcasting.

## Forecast verification
The implemented binary verifier calculates Brier score, Brier skill score against a climatology reference, mean log loss, reliability bins, confusion matrix, precision, probability of detection/recall, false-alarm ratio, critical success index and F1. Other metrics such as CRPS, ROC-AUC, NSE, KGE, RMSE, spatial IoU, lead time and ensemble spread-skill are catalogued but not yet implemented by this endpoint.

Use time-ordered out-of-sample verification, appropriate event definitions, class-imbalance handling, spatial/temporal dependence controls and calibrated reference forecasts. A high score on training data is not evidence of forecast skill.

## Operational and safety restrictions
- No automated public warning or emergency instruction is issued.
- No deterministic earthquake prediction is generated.
- No model output is suitable by itself for structural design, evacuation orders, insurance pricing or emergency dispatch.
- Operational alerts require authoritative national agencies, certified monitoring infrastructure, redundant telemetry, human governance and tested communication pathways.
- A hazard model is only enabled for a location when its inputs, spatial coverage, calibration, licensing and validation are fit for purpose.
- For risk estimates, preserve the distinction between hazard, exposure, vulnerability and consequence.
- Store source timestamps, catalogue version, retrieval time, model version, assumptions, units, uncertainty and licence/provenance with every future forecast.

## Next implementation gates
1. FDSN station metadata and waveform retrieval with quotas, network permissions and response metadata.
2. Instrument-response correction, phase picking, event association and magnitude solutions using ObsPy/validated workflows.
3. Download and validate GEM hazard curves and fault-source assets where licences permit; integrate OpenQuake as an optional engine.
4. Add validated GMPE logic trees, site conditions, exposure and vulnerability before publishing shaking/risk maps.
5. Build hindcast datasets and strict temporal/spatial holdouts for each hazard-specific forecasting method.
6. Add forecast versioning, scheduled ingestion, monitoring, drift detection, alert governance and national-agency integrations.
