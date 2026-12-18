# GGE validation and analysis capability audit

**Audit date:** 2026-12-18  
**Scope:** repository main branch, open research/data branches, CI evidence, implemented analytical methods, and a bounded public benchmark/source check.

## Executive finding

GGE already performs useful, deterministic analysis on supported inputs. It is not yet a complete operational GIS/remote-sensing analysis platform, and it is not yet a production AI/ML system. The distinction is important:

- **Verified in CI:** deterministic tabular profiling/transformation, GeoJSON validation and geodesic calculations, point clustering, exploratory time-series screening, selected soil/water chemistry calculations, ecological diversity indices, scientific equations/statistics, API wiring, input validation and security safeguards.
- **Not verified as a live end-to-end workflow:** acquisition of real Botswana climate rasters or satellite scenes, raster-pixel analysis, NetCDF variable-value analysis, multi-source data fusion, cloud migration, or production model inference.
- **Research-only:** MyceliaNet has been reviewed as a source-only candidate. No executable adapter, model weights, cleared training data or GGE inference integration is present.

## CI evidence checked

The repository's GitHub Actions workflow installs the project with development dependencies, runs `python -m pytest -q`, then runs `python -m ruff check app tests`.

Successful completed runs observed:
- Main push run: https://github.com/ThutoMo35/Global-GeoSpatial-Engine/actions/runs/50284106962
- Navigation controls PR #6: https://github.com/ThutoMo35/Global-GeoSpatial-Engine/actions/runs/50291460532
- Interoperability specification PR #7: https://github.com/ThutoMo35/Global-GeoSpatial-Engine/actions/runs/50292272959
- MyceliaNet research review PR #8: https://github.com/ThutoMo35/Global-GeoSpatial-Engine/actions/runs/50356543986

Each completed run reported success for dependency installation, the pytest suite and Ruff lint. These results validate the commit tested by each run; they do not validate every later branch-head change or live external service.

The reference-data PR #9 run https://github.com/ThutoMo35/Global-GeoSpatial-Engine/actions/runs/50357239729 also completed successfully, but it was not found for the latest PR #9 head when this audit was prepared. Its latest branch head must receive a fresh CI run before its result is considered current. PR #9 currently targets the MyceliaNet research branch, not main; merge order/retargeting must be resolved before the data catalogue reaches main.

## Implemented analysis capabilities

| Capability | Code evidence | Current boundary |
|---|---|---|
| Tabular profiling | `app/services/analytics.py` and `POST /api/v1/analytics/profile` | Descriptive statistics, missingness, distinct values, entropy, MAD flags and duplicate rows; typed numeric values are required. |
| Deterministic table transforms | `app/services/data_transform.py` and `POST /api/v1/data/transform` | Allowlisted filter, derive, sort, group, aggregate and deduplicate operations; bounded to 10,000 rows and does not mutate source input. |
| GeoJSON spatial checks | `app/services/spatial.py` | Geometry validity, WGS84 bounds, feature counts, bounding box, geodesic distance and area. |
| Spatial point clustering | `app/services/earth_intelligence.py` | Bounded haversine DBSCAN-like point clustering; scale and sampling dependent, not causal hotspot proof. |
| Time-series screening | `app/services/earth_intelligence.py` | Global z-score, rolling mean and CUSUM signals; exploratory only, input order must represent evenly spaced observations for time interpretation. |
| Soil/water chemistry | `app/services/environmental_samples.py` | Unit-gated screening derivations such as hardness, SAR, ionic charge balance, soil texture balance and ESP; not regulatory compliance certification. |
| Ecology | `app/services/ecological_research.py` | Shannon/Simpson diversity and evidence-weighted feasibility screening; advanced ecological models need validated field data. |
| Scientific methods | `app/services/scientific_core.py`, `statistics.py`, `geoscience.py` | Unit conversion, expression evaluation, numerical integration/differentiation, ODE/PDE examples, hypothesis tests and domain equations with assumptions. |
| Evidence governance | `app/services/evidence_guard.py` | Evidence links, abstention and review gating; traceability does not prove source truth. |

## Important analytical limitations found

1. **Raster and NetCDF readers are currently metadata readers.** `read_research_file` reports GeoTIFF CRS, bounds, dimensions, bands, dtypes and nodata; for NetCDF it reports variable names, dimensions and global attributes. It does not currently expose raster pixel arrays or NetCDF variable values to a general-purpose analysis pipeline. Therefore NDVI, land-cover classification, zonal raster statistics, terrain derivatives and raster change detection have not been demonstrated end-to-end.
2. **Time-series anomaly detection is a first-pass screen, not a validated detector.** The current `detect_patterns` calculates global z-scores over the entire series. A global mean/standard deviation can dilute a local event and does not model seasonality, trend, autocorrelation or irregular sampling. CUSUM is also an exploratory signal, not a confirmed change point.
3. **The AI Orchestra is an adapter shell.** It accepts caller-supplied model adapters and has a safe fail-closed default when no models are configured. It does not ship a trained production ensemble by default.
4. **Provider catalogues and connectors are not equivalent to live ingestion.** Some adapters require API keys or collection-specific rights checks; catalogue entries must not be represented as connected or live-verified without a real request and recorded provenance.
5. **Cloud migration remains a design specification.** PR #7 defines the intended architecture; it does not implement production object-store sync, cloud job workers or managed migration.
6. **The research-data manifest is not an acquired dataset library.** The 17 entries in `catalog/reference_datasets.json` are all currently `catalogued_not_acquired`. No bulk data or credentials are included.

## Bounded public-source checks

### GitHub benchmark data

Fetched the public Numenta NAB file `data/artificialNoAnomaly/art_daily_small_noise.csv` from:

https://github.com/numenta/NAB/blob/master/data/artificialNoAnomaly/art_daily_small_noise.csv

The file contains 4,032 five-minute samples spanning 2014-04-01 through 2014-04-14. A formula-level probe using the same global z-score calculation as GGE's current time-series detector produced:
- Mean: approximately 42.4384
- Population standard deviation: approximately 28.0736
- No baseline flags at absolute z-score >= 2.5, consistent with the file's no-anomaly designation.
- Adding 50 units to the midpoint sample produced an absolute global z-score of approximately 1.026, so the event was not flagged.
- Adding 100 units at the same point produced an absolute global z-score of approximately 2.804, so it was flagged.

This is a reproducible sensitivity warning, not a GGE API end-to-end benchmark. The source is a synthetic no-anomaly benchmark, not a real geospatial or Botswana observation dataset. A proper detector benchmark still requires labelled anomalous and normal series, seasonal/forward-chained splits, precision/recall, false-positive rate and detection delay.

### Earth-observation catalogue

The Copernicus Data Space STAC collections endpoint was reachable and returned collection metadata:

https://stac.dataspace.copernicus.eu/v1/collections

The catalogue includes Sentinel-2 and other products. This verifies catalogue discovery at the time checked, not acquisition or analysis of a Sentinel-2 asset. Authentication and product-specific licence/asset requirements still apply.

### Botswana/SADC climate source

The University of Botswana RAMP Lab confirms availability of CHIRPS v3 rainfall, CHIRTS-ERA5 temperature and NOAA MERRA reference evapotranspiration extracts for user-selected African areas and periods, in GeoTIFF or NetCDF, from 1981 to the latest available product date:

https://ubramplab.org/data/  
https://www.ubramplab.org/data/gridded/

The gridded portal describes 0.05-degree CHIRPS/CHIRTS-ERA5 data, approximately 5 km, and 0.1-degree MERRA reference ET, approximately 11 km. It documents units, nodata conventions, product-specific citation and bounded extraction limits. These source pages were inspected, but no RAMP raster or NetCDF file was downloaded into GGE and no Botswana rainfall trend/drought result is claimed in this audit.

## Priority validation work

1. Implement a real raster/NetCDF value pipeline with CRS-aware reprojection, nodata handling, band/time metadata, windowed reads and bounded memory use.
2. Acquire small, rights-cleared Botswana reference subsets from RAMP/CHIRPS, Copernicus DEM, WorldCover and Sentinel-2; preserve checksums, licences, source version, AOI, time range, units and attribution.
3. Add end-to-end tests that ingest those assets, compute known raster statistics/indices and compare results with independently calculated reference values.
4. Replace or supplement global z-score screening with rolling robust/seasonal baselines and forward-chained evaluation; test false positives on valid extremes and detection delay on labelled events.
5. Add cross-source validation (for example, CHIRPS against available station observations), spatial/temporal holdouts and uncertainty reporting.
6. Integrate AI models only after provenance/licensing, model-card, calibration, baseline comparison, spatial leakage and device-resource gates pass.
7. Implement cloud storage and migration only after local import/export round trips and interrupted-job recovery are tested.

## Acceptance rule

GGE should only label a source adapter or analysis workflow **live verified** after a real bounded acquisition succeeds, provenance and rights metadata are retained, the result is processed by GGE, and at least one independently checkable output is compared against a reference calculation. A passing unit test or catalogue entry alone is not enough.
