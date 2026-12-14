# Data governance

Every imported dataset should record: stable identifier, title, provider, source URL or catalogue ID, licence, attribution, access restrictions, acquisition/publication dates, update cadence, CRS, units, spatial and temporal coverage, resolution, processing history, quality checks and known limitations.

## Spatial integrity
- GeoJSON coordinates are longitude, latitude in WGS84.
- Never perform metric area/distance calculations directly on angular degrees.
- Choose an appropriate projected CRS for local metric analysis or use geodesic methods.
- Preserve original geometry and source CRS metadata.
- Report invalid geometries, missing values, duplicate records and coordinate anomalies.

## Evidence integrity
- Separate observed, modelled, interpolated and synthetic data.
- Distinguish measured species occurrences from predicted habitat suitability.
- Record model version, training/evaluation data, assumptions and uncertainty.
- Do not infer causation from correlation.
- Do not silently fill missing values or substitute a different geography.

## Privacy and sensitive data
Aggregate human population data where possible. Restrict access to sensitive species locations, private parcels and personal/household information. Apply data minimisation, purpose limitation and retention controls.
