# GGE Offline Navigation Package Contract

**Status:** Version 1.0 metadata validation only. This is not an offline routing engine, tile downloader, local package installer or navigation-safety certification.

## API

POST /api/v1/navigation/offline/packages/validate accepts a JSON object containing a manifest. It validates metadata and returns separate validation, freshness, rights and integrity states. Requests above 512 KB are rejected before JSON parsing. It performs no filesystem reads, downloads, external requests or routing calculations.

## Manifest fields

- schema_version: 1.0.0.
- package_id: stable lowercase identifier.
- created_at and expires_at: timezone-aware ISO-8601 timestamps.
- max_offline_age_days: maximum allowed age for the package, graph and source snapshots.
- region: human-readable name and WGS 84 / OGC:CRS84 bounding box [west, south, east, north]. This initial contract rejects antimeridian-crossing boxes.
- routing_engine: engine ID (OSRM, Valhalla or GraphHopper), exact version, profile, graph build timestamp and declared SHA-256.
- sources: provider and dataset IDs, dataset version, source update and retrieval times, licence identifier, attribution, and separate offline-use and redistribution declarations.
- assets: relative POSIX path, media type, positive byte size and declared SHA-256 for every package asset.

The metadata validator caps manifests at 512 KB at the API boundary, 10,000 assets, 100 source records, 2 GiB per asset and 20 GiB total declared asset size. Paths must be relative, unique and free of traversal, drive prefixes and backslashes.

## Status semantics

- validation_status=metadata_valid means only that the manifest structure and bounded metadata passed validation.
- freshness.status is fresh, stale or expired. Staleness checks package age, routing graph age and the oldest source dataset update against max_offline_age_days; expiry takes precedence.
- rights.status=declared_offline_use_permitted_unverified means every source declares offline use as permitted. It is not a legal determination. Any false declaration blocks that status.
- integrity.status=not_verified means SHA-256 strings were syntax-checked but asset bytes were not read or hashed.
- offline_route_ready is always false in this version. Local asset hashes, graph-engine compatibility, map coverage, route restrictions and licence evidence require separate verification.

Do not interpret a fresh manifest as proof that roads are current, navigable, open, legal or safe. Navigation remains advisory; offline maps must expose age and coverage warnings.

## Tile and routing format decisions

PMTiles v3 is a candidate single-file tile archive. The PMTiles specification is public domain/CC0 where applicable; reference implementations are BSD-3-Clause. Tile contents retain their own dataset licences and attribution. PMTiles is a map-tile container, not a routing graph.

OGC GeoPackage 1.4.0 is a second candidate container when an offline bundle needs vector features, raster tile matrix sets and non-spatial tables in one SQLite database. GeoPackage is an interoperable data container, not a portable routing graph. MapLibre GL JS supports custom resource protocols and a PMTiles integration, but browser map rendering does not confer Android Auto, Android Automotive OS or CarPlay eligibility.

Valhalla graph tiles are a separate, engine-specific routing data structure. Valhalla documents regional graph tiles for client-side and disconnected routing. OSRM and GraphHopper remain candidates for separately benchmarked self-hosted adapters. GGE does not treat one engine's graph files as portable to another.

OpenStreetMap data are ODbL 1.0; attribution and share-alike obligations may apply. Do not bulk-prefetch public OSM tile-server content for offline packages. Use self-hosted tiles or a provider whose terms explicitly permit the intended offline use and redistribution.

## Security and operational boundaries

- The validator does not accept URLs, local filesystem paths or shell commands.
- It does not download, unpack or inspect package assets.
- It does not verify licence declarations or attribution rights.
- It does not execute OSRM, Valhalla or GraphHopper.
- It does not pair GNSS receivers, parse NMEA/RTCM, connect to NTRIP or survey instruments.
- It does not enable CAN/OBD writes or autonomous vehicle control.

Before an offline package can be marked ready, GGE still needs a trusted local asset verifier, atomic package installation, storage quotas, signed manifests, rollback, expiry enforcement, routing-engine-specific graph validation, route coverage and restriction tests, and a human-reviewed rights record.


## Format references
- [PMTiles v3 specification and licence](https://github.com/protomaps/PMTiles)
- [MapLibre custom protocol API](https://maplibre.org/maplibre-gl-js/docs/API/functions/addProtocol/)
- [OGC GeoPackage 1.4.0 standard](https://www.ogc.org/standards/geopackage/)
- [Valhalla tiled graph architecture](https://github.com/valhalla/valhalla/blob/master/docs/docs/start/introduction.md)
