# GGE Navigation Exchange Profile

**Status:** Initial bounded file-exchange implementation. This is not an offline routing engine, GNSS receiver driver, vehicle integration or survey-grade positioning certification.

## API

The router is mounted under the configured API prefix (currently `/api/v1`):

- `POST /navigation/exchange/import`
- `POST /navigation/exchange/export`

Import accepts `format` (`geojson`, `gpx`, `kml`) and a UTF-8 `content` string. Export accepts `format` and a GeoJSON `feature_collection`. Responses contain normalized features, feature/position counts, media type, coordinate reference system and explicit warnings. No external service or device is contacted.

## Bounded profile

- Maximum document size: 2,000,000 UTF-8 bytes.
- Maximum features: 10,000.
- Maximum coordinate positions: 50,000.
- Horizontal CRS: WGS 84 / OGC:CRS84.
- Coordinate order: longitude, latitude.
- Supported geometries: Point, LineString and MultiLineString.
- Legacy GeoJSON `crs` members are rejected; reproject before exchange.
- XML DTD/entity declarations are rejected. XML parsing is local and does not resolve caller-supplied URLs.
- Unsupported geometries, non-finite coordinates, invalid bounds and null geometries on GPX/KML export are rejected.

## Format coverage and known losses

**GeoJSON:** RFC 7946 Feature and FeatureCollection objects. The optional third coordinate is interpreted as height above/below the WGS 84 reference ellipsoid. Polygon, MultiPoint, GeometryCollection and other geometry types are outside this first navigation profile.

**GPX:** GPX 1.1 waypoints, routes, tracks and multiple track segments. A GPX route remains a route when re-exported; a GPX track remains a track. New LineString/MultiLineString data without GPX route metadata export as tracks. GGE feature IDs and arbitrary JSON properties are carried in a namespaced GPX extension (`urn:gge:navigation:1`); external applications may discard extensions. GPX timestamps, geoidheight, fix, satellites, HDOP/VDOP/PDOP, links, symbols and other vendor extensions are not yet mapped.

**KML:** KML 2.2 namespace and the supported KML 2.2/2.3 core subset: Point, LineString and homogeneous MultiGeometry LineStrings. KML styles, folders, tours, overlays, tessellate/extrude flags, gx:Track, mixed MultiGeometry and other geometry types are not preserved. GGE IDs and properties use ExtendedData with a GGE extension.

**Property behaviour:** GPX/KML exports use an empty property object when GeoJSON properties are null. GPX/KML exports cannot represent a null geometry. This is a documented normalization, not a claim of byte-for-byte round-trip identity.

## Vertical values: do not silently transform

Vertical coordinates have different semantics across these formats:

- RFC 7946 GeoJSON's optional third coordinate is metres above/below the WGS 84 reference ellipsoid.
- GPX 1.1 has `ele` and a separate `geoidheight` element; the schema states WGS 84 coordinates and metric measurements, but this adapter does not infer or transform the vertical reference from `ele`.
- OGC KML 2.3 uses the WGS 84 EGM96 geoid as its vertical datum for absolute altitude; `relativeToGround` is terrain-relative and `clampToGround` ignores the altitude component and projects to terrain. The adapter retains the raw value and altitudeMode rather than pretending these modes share one numeric reference.

The adapter therefore keeps GPX `ele` and KML altitude values in the `gge_vertical_observations` property, including source format and (for KML) altitudeMode. It does not place these values into GeoJSON's third coordinate. GeoJSON 3D exports to GPX/KML are rejected until an explicit, verified vertical-datum transformation is available. Cross-format vertical observations remain properties rather than being rewritten as another format's altitude.

## Safety, licensing and provider boundaries

- Uses Python standard-library JSON/XML parsing; no new runtime dependency, paid SDK or external API.
- The GPX schema is referenced, not bundled or copied. The OGC KML standard is copyrighted; OGC publishes a royalty-free, non-discriminatory implementation license subject to its stated conditions. No standard text/schema is embedded in GGE and no separate licence was purchased or accepted for this change.
- RFC 7946 is the IETF GeoJSON specification. Coordinate and vertical semantics are implemented from the published standard.
- This API has no external API quota or geographic-coverage dependency. It operates on user-supplied content only.
- Public OpenStreetMap tile servers prohibit bulk prefetch/offline tile downloads. GGE offline map packages must use self-hosted tiles or a provider whose licence/terms explicitly permit offline use. File exchange alone does not make maps or routing available offline.
- Android raw GNSS support is device-dependent at the field level. Android documents raw measurements as mandatory on Android 10+ devices, while some fields (including ADR/carrier phase and multi-frequency) remain chipset-dependent. GGE must capability-detect each device; this API does not access GNSS.
- Android Auto/AAOS require eligible app categories and driver-distraction-compliant templates. CarPlay navigation requires Apple's relevant entitlement and approval. This API is independent of those platforms and does not project an app to a vehicle.
- No CAN/OBD write path, vehicle control, pairing, device discovery, NMEA, RTCM or NTRIP connection is implemented here.

## Verification

The isolated local harness runs 12 tests covering GeoJSON/GPX/KML round trips, GPX route preservation and schema element order, KML/GPX vertical observation preservation, rejection of invalid coordinates and legacy CRS, XML DTD/entity rejection, unsupported geometries and API import/export. Full repository CI remains the acceptance gate for this branch.
