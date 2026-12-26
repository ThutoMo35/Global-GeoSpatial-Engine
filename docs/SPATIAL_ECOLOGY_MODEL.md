# GGE spatial ecology scenario contract

## Endpoint

`POST /api/v1/ecology/spatial/simulate`

The endpoint accepts either a bounded inline GeoJSON FeatureCollection or a snapshot from GGE's append-only temporal feature store. Exactly one source is required. Temporal-layer reads require an explicit timezone-aware `as_of` timestamp.

## Habitat patch input

Each feature must be a valid WGS84 GeoJSON Polygon or MultiPolygon with a unique feature ID. Required numeric properties:

| Property | Meaning | Unit / range |
|---|---|---|
| `initial_population` | Starting population count in the patch | non-negative individuals or explicitly defined count units |
| `carrying_capacity` | Baseline patch carrying capacity | positive, same count units as population |
| `growth_rate` | Intrinsic growth rate | per simulation year, 0..5 |
| `rainfall_mm` | Rainfall for the selected observation period | mm |
| `rainfall_optimum_mm` | Species-specific reference rainfall | mm |
| `rainfall_tolerance_mm` | Response-curve scale | mm, positive |
| `temperature_c` | Temperature for the selected observation period | degrees C |
| `temperature_optimum_c` | Species-specific reference temperature | degrees C |
| `temperature_tolerance_c` | Response-curve scale | degrees C, positive |
| `vegetation_support` | Normalized vegetation-support score | 0..1; not raw NDVI |
| `habitat_quality` | Habitat quality multiplier | optional 0..1, default 1 |
| `disease_pressure` | Scenario pressure index | optional 0..1, default 0 |
| `invasive_pressure` | Scenario pressure index | optional 0..1, default 0 |

All source observations should retain `observed_at`, source identifier, units, method, licence and quality metadata. The model now returns a **metadata-declaration, unit and timestamp-syntax audit** per patch and at collection level. It checks for `source`, `observed_at`, `source_license`, `method`, `species_id`, `response_curve_reference`, rainfall and temperature periods, vegetation metric/source/processing, and canonical unit declarations: `rainfall_unit="mm"`, `temperature_unit="degC"` (or `"°C"`), and `vegetation_support_scale="0-1"`. Incorrect unit declarations are reported separately from missing fields.

For inline GeoJSON, `observed_at` must parse as ISO-8601 and include an explicit timezone. Invalid or timezone-naive values are reported in `provenance_invalid_fields` and make the patch's metadata-completeness flag false. The temporal feature store independently requires timezone-aware timestamps and normalizes them to UTC for snapshot queries. The API's `as_of` timestamp selects the latest stored feature version at or before that instant; regression tests cover multiple historical versions of the same habitat patch.

This audit is deliberately not a licence or scientific verification service: it does not resolve SPDX identifiers or URLs, authenticate providers, verify methods, establish that a species-response citation is suitable, or check that observations are true. A complete metadata-declaration and timestamp-syntax result must not be described as verified provenance.

**Population units:** `initial_population` and `carrying_capacity` represent patch totals in the same count units. They are not interchangeable with density. If source data are densities, callers must convert them to patch totals using a defensible patch-area calculation before simulation. The current model does not area-weight density or movement between unequal-area patches.

## Model behaviour

- Habitat suitability combines habitat quality, normalized vegetation support, and Gaussian rainfall and temperature response curves.
- Patch growth uses logistic growth with suitability-adjusted carrying capacity.
- Disease and invasive pressure apply explicit scenario mortality coefficients.
- Dispersal uses WGS84 geodesic distance between representative points, within a user-specified maximum distance. Destinations are weighted by suitability and inverse distance.
- Monte Carlo runs sample growth, disease, invasive and dispersal multipliers uniformly around configured values. Output includes patch-level mean, empirical 5th/95th percentiles and probability of a decline exceeding 20%.
- Sensitivity outputs are Pearson correlations between sampled parameter multipliers and total final population. They are exploratory associations, not Sobol indices or causal effects.
- Hotspots combine modelled habitat unsuitability, stress pressure and population decline. They are screening flags only.

## Temporal store integration

Set `input_layer` and a timezone-aware ISO-8601 `as_of` to read a time-aware GGE layer snapshot. Set `persist_output=true`, `output_layer` and a timezone-aware ISO-8601 `scenario_time` to append modelled results to a separate temporal layer. The API rejects timezone-naive timestamps before querying or writing the temporal store. UTC `Z` and explicit offsets such as `+02:00` are accepted. The default is not to persist.

Every returned modelled feature is tagged with `source_type=modelled`, `model_output=true`, `observation_status=modelled_not_observed` and `model=GGE spatial patch population scenario v1`, whether or not persistence is requested. If input properties contain `source_type`, `observation_status` or `model`, their original values are retained as `input_source_type`, `input_observation_status` and `input_model`. Original source, licence, observation-time, method and quality metadata remain attached. Persisted outputs additionally receive the explicit scenario timestamp and are appended to a separate model-output layer. These lineage labels do not independently verify source truth, licensing or scientific validity.

## Limits and non-claims

- Maximum 100 habitat patches, 50 simulation steps and 200 Monte Carlo runs per request.
- The current spatial engine models one population, not a coupled predator-prey system or multi-species food web.
- Environmental conditions are held constant within a scenario; seasonal and time-varying forcing is not yet implemented.
- Dispersal is a simple distance-limited scenario, not a calibrated movement model or proven corridor.
- Environmental data ingestion, species-specific parameter fitting, detection correction, external validation and operational forecasting are not implemented by this endpoint.
- GeoJSON outputs are map-ready data, not a claim that a map UI has been deployed.
- Outputs are not conservation prescriptions, disease detections or proof of ecological events.

## Browser workspace

The static GGE workspace now includes a spatial ecology scenario form and an SVG patch-footprint view. It colors returned habitat polygons by the modelled ecological-stress score and exposes the scenario summary and hotspot GeoJSON. Its built-in sample is explicitly synthetic. This is a lightweight geometry visualization, not a basemap, tile service, full GIS renderer or proof of deployment. No external map provider is called.
