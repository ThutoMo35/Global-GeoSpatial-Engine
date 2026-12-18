# GGE Interoperability, Data Migration and Cloud Support

## Purpose
GGE must work as an interoperable geospatial workspace rather than a closed data silo. Users should be able to bring existing spatial projects and datasets into GGE, inspect and transform them through a guided workflow, and export data and deliverables back to the tools and organisations they already use.

This document defines the implementation contract and phased acceptance criteria. It does not claim that every connector or cloud provider is already operational.

## User experience
Add a first-class **Data Hub** with three plain-language actions:
1. **Bring data in** — upload files or folders, connect to a supported service, or select a cloud object location.
2. **Move or synchronise data** — create a migration job between a source and destination, preview the changes, and run it with progress and a resumable job record.
3. **Send data out** — export selected layers, rasters, tables, maps, metadata, or a complete portable project package.

The guided wizard should detect file types and multi-file datasets; show compatibility status; preview layers, geometry, attributes, raster bands, time dimensions, CRS, extent and size; suggest but never silently apply reprojection; preserve metadata and precision; allow workspace/naming/overwrite/append choices; estimate cloud storage and egress costs; and produce a report and manifest. Original source assets remain unchanged by default.

## Interoperability matrix
### Vector and database formats
- GeoPackage (.gpkg), GeoJSON, FlatGeobuf, GeoParquet, CSV/TSV with coordinate or geometry columns.
- ESRI Shapefile plus sidecars, File Geodatabase (.gdb), KML/KMZ, GPX, MapInfo TAB/MIF-MID, DXF.
- PostGIS and compatible PostgreSQL spatial databases; DuckDB spatial/GeoParquet.
- ArcGIS and QGIS workflows through standard exchange formats, database connections, OGC services and project-package metadata. Do not claim native editing of proprietary project files unless a licensed, tested adapter is installed.

### Raster, scientific and multidimensional formats
- GeoTIFF and Cloud Optimized GeoTIFF (COG), JPEG2000, ERDAS Imagine IMG where GDAL support is available.
- NetCDF, HDF5 and Zarr; GRIB where the required backend is available.
- Preserve CRS, affine transform, nodata, scale/offset, units, band descriptions, time coordinates, variable attributes and masks where supported.

### Services and catalogues
- OGC API Features, Tiles and Records where implemented; WMS, WMTS and WFS.
- STAC API/catalogues and STAC Item/Collection assets; XYZ tiles and documented REST APIs.
- SensorThings and registered provider adapters where available. Remote services are read-only by default; write access requires explicit configuration and confirmation.

### Exchange outputs
- GeoPackage, GeoJSON, FlatGeobuf, GeoParquet, Shapefile (with limitations warning), KML/KMZ, GPX, CSV, GeoTIFF/COG, NetCDF/Zarr where supported.
- Portable GGE project bundle with selected assets/references, configuration, styles, processing history, provenance, licence notices and checksums.
- OGC services and STAC publication as separately configured destinations.

## Migration pipeline
1. **Acquire**: local upload, mounted folder, remote URL, database query, STAC asset or cloud object. Enforce host allow-lists and safe archive extraction.
2. **Quarantine and inspect**: file signatures, archive-bomb/path traversal protection, malware-scanning hook, size limits, checksum and rights metadata.
3. **Inventory**: layers, tables, bands, variables, dimensions, CRS, schema, extent and dependencies.
4. **Preflight**: geometry, CRS, schema, field truncation, encoding, nodata, time axes, duplicate identifiers and target constraints.
5. **Plan**: transformations, field mappings, reprojection, conversion, partitioning, overwrite/append rules, cost estimates and warnings.
6. **Execute**: asynchronous resumable job; bounded worker resources; idempotency key; per-asset/layer checkpoints; cancellation and retry.
7. **Verify**: compare counts, bounds, CRS, schema, raster dimensions/bands, checksums where meaningful and sampled values. Report lossy transformations.
8. **Commit and catalogue**: register outputs, lineage, provenance, licence, checksums, timestamps, actor and migration report.
9. **Rollback**: remove only newly created destination objects or restore a prior version where supported. Never delete the source as rollback.

### Proposed versioned API contract
- GET /data/interoperability/formats — supported formats, capabilities and optional dependencies.
- POST /data/imports/inspect — inspect uploaded/referenced data and return preflight report.
- POST /data/migrations/plan — validate migration and return plan, warnings and estimates.
- POST /data/migrations — create job from approved plan.
- GET /data/migrations/{job_id} — progress, stage, counts, warnings and result.
- POST /data/migrations/{job_id}/cancel — request cancellation.
- GET /data/migrations/{job_id}/report — machine-readable and human-readable report.
- POST /data/exports and GET /data/exports/{job_id} — asynchronous exports and portable bundles.
- GET /cloud/providers — configured provider capabilities only; never return credentials.

These are proposed route contracts, not a claim that the endpoints already exist.

## Cloud support
Use a provider-neutral storage interface so deployments can run local-only, cloud-only or hybrid:
- S3-compatible object storage (AWS S3, MinIO and compatible services) as the first object-store adapter.
- Azure Blob Storage and Google Cloud Storage as subsequent adapters behind the same interface.
- PostgreSQL/PostGIS for shared spatial metadata and transactional vector data; retain SQLite/local mode for single-user/offline installations.
- DuckDB for analytical and columnar workflows; object storage for large immutable raster and scientific assets.
- STAC as the interoperable geospatial asset catalogue; COG and Zarr for cloud-efficient raster/multidimensional access.
- Optional queue and worker deployment for long-running conversions; local mode remains usable without a cloud account.

### Deployment profiles
- Local desktop/single-node Docker Compose.
- Single-tenant cloud deployment with managed database and object storage.
- Scalable hybrid deployment with API, job queue, isolated workers, PostGIS, object storage, catalogue and observability.
- Kubernetes/Helm packaging only after Compose deployment and health checks are stable.

### Cloud security and governance
- Credentials are server-side secrets or workload identities; never embed keys in browser code, project bundles, logs or API responses.
- Use short-lived scoped credentials or signed URLs for object transfers.
- TLS in transit, encryption at rest, tenant/workspace isolation, least-privilege IAM, audit logs and configurable retention.
- Apply country/project data-residency settings and record storage region in asset metadata.
- Estimate storage, request and egress costs before large transfers; require confirmation above configured thresholds.
- Support backup, versioning, retention and restore drills. Sync must not overwrite a newer remote version without a conflict decision.
- Public buckets and anonymous write access are never defaults.

## Architecture boundaries
- Keep UI independent of provider-specific SDKs.
- Put format adapters behind a common reader/writer interface and report optional dependency availability through capability discovery.
- Use GDAL/OGR through tested Python bindings or isolated command-line workers for broad conversion; use pyogrio/geopandas, rasterio, xarray, netCDF4, pyarrow/GeoParquet and database drivers as optional pinned extras.
- Isolate untrusted parsing and archive extraction in bounded workers. Never execute macros, embedded scripts, project expressions or external project actions during import.
- Store large assets outside the relational metadata database; catalogue stable asset IDs, object keys, checksums and provenance.
- Keep existing navigation exchange and research-upload safeguards; unify them behind the Data Hub rather than creating competing upload paths.
- Reuse existing connector rights checks, provenance, offline-package validation and workflow job infrastructure where possible.

## Phased delivery
### Phase 1 — Local interoperability foundation
- Format capability registry and dependency reporting.
- Guided upload/inspect/import/export for GeoPackage, GeoJSON, Shapefile, KML/KMZ, GPX, CSV and GeoTIFF.
- Multi-file grouping, CRS/schema preview, safe archive extraction, job reports and round-trip tests.
- UI Data Hub and clear error/warning messages.

### Phase 2 — Professional GIS and scientific workflows
- QGIS/ArcGIS exchange recipes, File Geodatabase where backend support is available, MapInfo, CAD DXF, PostGIS, DuckDB, COG, NetCDF and Zarr.
- STAC and OGC service connection wizard.
- Reprojection and schema mapping with explicit loss reports.

### Phase 3 — Cloud and hybrid
- S3-compatible object store and MinIO integration first; then Azure Blob and GCS.
- Cloud asset browser, signed transfer, resumable multipart uploads, lifecycle/versioning and cost estimates.
- PostGIS shared workspace, asynchronous workers, backup/restore and deployment profiles.

### Phase 4 — Managed migration and synchronisation
- Repeatable migration templates, scheduled sync, conflict resolution, incremental transfers and organisation-level governance.
- Additional provider adapters only after integration tests and rights/security review.

## Acceptance criteria
- A non-specialist can import a supported file using the wizard without knowing GDAL commands.
- A multi-file Shapefile and zipped dataset are detected as one dataset and safely unpacked.
- Preflight identifies CRS, extent, layers, fields, geometry problems and likely lossy conversions before execution.
- Import/export round trips preserve supported geometry, attributes, CRS and raster metadata within documented tolerances.
- Jobs expose progress, cancellation, retries, resumability and a report; failed jobs do not leave falsely published partial datasets.
- Source data is not modified or deleted by default.
- Cloud transfers use server-side credentials, scoped access, audit records and explicit cost/overwrite confirmation.
- Local/offline operation remains functional when cloud providers are unconfigured or unavailable.
- Tests cover malicious archives, oversized inputs, invalid CRS, unsupported formats, interrupted transfers, duplicate jobs, permissions and cross-tenant access.
- Documentation distinguishes implemented adapters from planned adapters and optional dependencies.

## Implementation note
The current repository already has bounded research readers, external data adapters, navigation exchange, workflow support, provenance/rights checks and a format-catalogue direction. This design should consolidate those capabilities behind one Data Hub and avoid duplicating existing routes. Native proprietary project editing and production cloud hosting require verified adapters, credentials, deployment infrastructure and end-to-end tests; listing a format or provider here is not evidence that it is live.