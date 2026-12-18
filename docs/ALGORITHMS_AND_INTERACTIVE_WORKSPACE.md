# GGE Algorithms and Interactive Workspace

Copyright © 2026 ACM Studios Botswana. All Rights Reserved.

## Deterministic algorithms added
- Tabular data profiling: field coverage, missingness, distinct values, Shannon entropy, numeric distribution summaries, interpolated quartiles, population standard deviation, median absolute deviation (MAD) and modified robust z-score outlier flags.
- Duplicate-row detection using canonical row representations.
- Bounded input: 10,000 rows and 100 columns per profiling request.
- Explicit non-destructive semantics: outliers are flagged, not removed; missingness is reported, not imputed.

## REST
POST /api/v1/analytics/profile with JSON body:
{"records":[{"rain_mm":12.5,"station":"A"},{"rain_mm":null,"station":"B"}]}

## Method limitations
Numeric values are not inferred from strings. Robust outlier positions index the finite numeric subset. Entropy depends on categorical representation and should not be compared across differently sampled populations without care. Duplicate matching is exact after deterministic key ordering, not fuzzy entity resolution. These statistics do not establish causation, representativeness, data authenticity or scientific validity.

## Interactive workspace
The dashboard provides backend status, quarantined text upload, provider discovery, archaeological search and a JSON table-profiler panel. All operations are explicit user actions. Results are presented with method/limitations; no data are silently modified.
