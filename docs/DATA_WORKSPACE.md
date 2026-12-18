# GGE data workspace

The data workspace adds one canonical append-only tabular observation ledger. It reuses the existing allowlisted provider adapters in `data_connectors.py` rather than duplicating HTTP clients, source registries, or provider policy checks.

- `POST /api/v1/data-workspace/ingest`: bounded manual JSON batch intake.
- `POST /api/v1/data-workspace/poll`: on-demand provider poll followed by provenance-preserving ingestion.
- `POST /api/v1/data-workspace/compare`: descriptive current-versus-historical numeric summaries.
- Exact payload hashes make repeated submissions idempotent within the same dataset/source/key/time. Cross-source matches and changed revisions are retained to protect provenance and scientific history.
- The ledger is append-only. It does not overwrite historical values or infer that two measurements from different sensors are interchangeable.
- Poll is on-demand, not a continuously running scheduler. Continuous streaming needs a separately deployed worker, schedule, quota controls, retry/backoff, dead-letter handling and monitoring.
- Existing `temporal_layers.py` remains the canonical GeoJSON spatial-history store; this ledger is for tabular observations. Do not copy spatial features into it.
- Existing `research_uploads.py` and `research_readers.py` remain the file intake/readers. They already cover CSV/TSV, JSON/GeoJSON, PDF, NetCDF, GeoTIFF and shapefile ZIP with optional scientific readers; spreadsheet extras cover XLS/XLSX. Unsupported office formats should be added as bounded optional readers, not guessed as plain text.
- Spreadsheet and presentation uploads remain quarantined until parsing is explicitly requested and run in an isolated worker. PowerPoint parsing and a full document editor are not implied by file upload acceptance.
- Cut/copy/paste/select-all/highlight/crop/zoom are presentation/editor interactions. Apply them to a workspace/editor component, never mutate source files automatically. Truncate and append must be explicit, reversible operations with an audit record.
- Excel import/export should preserve column types, units, CRS, missing values and source metadata. PowerPoint export should be a generated report, not a lossy conversion of source data.
