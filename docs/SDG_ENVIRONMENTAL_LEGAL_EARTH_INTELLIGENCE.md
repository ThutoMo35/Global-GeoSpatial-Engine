# SDG, environmental, legal and Earth intelligence

## Modules and API

- `GET /api/v1/earth-intelligence/catalogue`: provider status, environmental aspect register and legal instrument index.
- `GET /api/v1/earth-intelligence/sdg/goals`: live UNSD SDG goal/target/indicator hierarchy.
- `GET /api/v1/earth-intelligence/sdg/observations`: indicator observations; area_code defaults to Botswana M49 code 72.
- `GET /api/v1/earth-intelligence/meteorology/forecast`: Open-Meteo forecast by WGS84 coordinate.
- `GET /api/v1/earth-intelligence/geology/nearby`: Macrostrat regional map-unit context by coordinate.
- `GET /api/v1/earth-intelligence/hydrology/usgs`: USGS monitoring data; United States only.
- `POST /api/v1/earth-intelligence/patterns/timeseries`: descriptive anomaly, rolling mean and CUSUM signals.\n- `POST /api/v1/earth-intelligence/patterns/spatial-clusters`: haversine DBSCAN-like clustering of WGS84 points.

## Provider boundaries

UNSD SDG API is the official SDG data API; retain goal/target/indicator/series, area M49 code, units, dimensions, source, time period, bounds, footnotes and release metadata. Do not compare different series without checking definitions and disaggregation.

Open-Meteo provides model-based forecasts and historical products. It is not the Botswana Department of Meteorological Services warning authority. ERA5/CDS is catalogued for authenticated dataset retrieval; dataset terms must be accepted. CHIRPS v3 is a gridded rainfall dataset for 60N-60S; it is a dataset/download integration, not represented as a station API.

Macrostrat API v2 provides regional geological map units and stratigraphic context. CC BY 4.0 attribution and original map references must be retained. It is not site-scale engineering geology.

USGS Water Data API covers USGS monitoring locations in the United States, not Botswana. HydroSHEDS/HydroRIVERS are global modelled hydrography products available as downloads; they are not real-time gauge readings. Botswana operational hydrology requires locally authoritative sources and station data.

## Environmental aspects

The aspect register is a starting point for EIA/ESIA scoping: air; water; land/soil; biodiversity/ecosystem services; climate/hazards; noise/light; waste/chemicals; cultural/archaeological heritage. For each project, identify activities/pressures, receptors, pathways, spatial/temporal extent, baseline evidence, significance criteria, mitigation hierarchy, residual impacts, monitoring indicators and responsible parties.

## Legislation and treaties

The legal register is an index, not a compliance determination. Botswana records point to the Attorney General's e-Laws portal; verify current consolidated Acts, amendments, subsidiary legislation, commencement and permit conditions. International treaty entries do not imply Botswana ratification, accession, domestic incorporation or applicability. Those must be verified from official treaty-status records and local counsel.

## Pattern analytics

The first deterministic suite provides global z-score anomalies, rolling means and a two-sided CUSUM shift signal. It does not yet implement seasonal decomposition, Mann-Kendall trend tests, Sen slope, spatial autocorrelation, clustering or image classification. Inputs must be ordered and regularly spaced for temporal interpretation. Signals are exploratory and do not establish causation.

## MCP

Tools are exposed through the optional stdio MCP server: provider/aspect/law catalogue, SDG goal/indicator retrieval, weather forecast, geological context, USGS water retrieval and time-series pattern analysis.

## Provenance and safety

Store source URL, provider, dataset/version, retrieval timestamp, units, CRS, spatial/temporal resolution, processing history, quality flags, uncertainty and licence. Keep observations separate from model estimates. Never label a catalogue entry as a connected API. Do not treat regional map data or gridded products as site investigations or certified engineering outputs.
