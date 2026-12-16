# GGE Data Provider Catalogue

Copyright © 2026 ACM Studios Botswana. All Rights Reserved.

The machine-readable candidate registry is catalog/providers.json. Driver contracts and credential names are in config/drivers.json.

| Domain | Candidate | Key terms / access conditions |
|---|---|---|
| EO | Copernicus Data Space | Sentinel data free/open; registration for many downloads/services; quotas |
| EO | USGS Landsat Collection 2 | No-cost archive; account needed for many tools/API operations |
| Rainfall | CHIRPS v3 | Public domain dedication; preliminary/final products distinguished |
| Population | WorldPop v3 | CC BY 4.0; basic API no key; estimates are modelled |
| Biodiversity | GBIF | Public occurrence search; bulk download account; record-level licences |
| Soil | ISRIC SoilGrids | CC BY 4.0; REST API currently paused, use downloads/WMS |
| Base geography | Natural Earth | Public domain; generalized cartography, not legal boundaries |
| Elevation | GEBCO 2026 | Public domain with attribution; not navigation-grade |
| Conservation | Protected Planet | Token; API not for commercial use; separate commercial access needed |
| Transport/base map | OpenStreetMap | ODbL obligations; endpoint usage policies |
| Hydrology | HydroSHEDS | Verify product licence; modelled hydrography needs local validation |

All entries are catalogued candidates, not live-connected feeds. Mark connected only after terms/credentials approval, endpoint health, sample retrieval, metadata/checksum validation and reviewed test import.

Botswana additions should include national authoritative boundaries, cadastral/land rights, census, gauges, dams, boreholes, geology, utilities, protected areas, permits and planning instruments only with documented source-owner access rights. Government data is not automatically open.


## API quota and rights review — 2026-12-16

The machine-readable provider registry now records current interface-specific limits. These are documentation snapshots, not reserved capacity; re-check the provider's live terms and account quota before scheduling ingestion.

| Provider | Current published limit / access condition | Operational implication |
|---|---|---|
| Copernicus Data Space general user | S3: 2,000 requests/minute, four concurrent connections, 20 MB/s per connection and 12 TB rolling 30-day transfer. Sentinel Hub: 300 requests/minute, 10,000 requests/month and processing-unit limits. Direct COG access: 50,000 requests/month. openEO: 12 requests/minute and 10,000 monthly processing units. | Quotas differ by interface; 2,000/minute is S3-specific. Cache, batch, monitor account quotas and preserve product-specific licences. |
| OpenAQ v3 free general use | 60 requests/minute and 2,000/hour per API key. Rate-limit headers expose used, remaining and reset values. | Use bounded sensor/time queries, cache and back off on HTTP 429. The global catalogue does not guarantee Botswana station coverage or continuity. |
| GBIF occurrence search | Search API rate is load-dependent; GBIF does not guarantee a fixed request rate. HTTP 429 requires backoff. | For long-running searches (roughly over 15 minutes), use the registered-account asynchronous download API. Preserve publisher identifiers, record-level licences and download DOI citations. |

### Licence and coverage controls

- Copernicus Sentinel data are generally free/full/open, but this does not make every service, processed product, third-party dataset or API output automatically unrestricted. Preserve collection/product terms, processing baseline, attribution and checksums.
- OpenAQ records may contain provider-specific licence and source metadata. Retain those fields with every measurement; do not assume all contributed records share one licence.
- GBIF dataset publishers choose licences. Retain the licence and publisher/ownership identifier at record level and cite download DOIs where available. The dataset publisher's licence takes precedence where it conflicts with general GBIF terms.
- OpenAQ and GBIF are global catalogues with uneven observation density. Botswana station/occurrence coverage, sensor freshness and spatial bias require an actual bounded query before use; no live query was run during this review.

References:
- [Copernicus Data Space quotas and limitations](https://documentation.dataspace.copernicus.eu/Quotas.html)
- [OpenAQ API v3 rate limits](https://docs.openaq.org/using-the-api/rate-limits)
- [OpenAQ API key and header requirements](https://docs.openaq.org/using-the-api/api-key)
- [GBIF API rate limits](https://techdocs.gbif.org/en/openapi/)
- [GBIF occurrence download API](https://techdocs.gbif.org/en/data-use/api-downloads)
- [GBIF Data User Agreement](https://www.gbif.org/terms/data-user)


## New observation interoperability standard — OGC SensorThings API 2.0

OGC published SensorThings API Version 2.0 on 30 November 2026. The standard is freely available to implement, aligns the API definition with OData 4.01 and updates the observation model around OGC Observations, Measurements and Samples (OMS), aligned with ISO 19156:2023. OGC describes use for real-time sensors, legacy observations, laboratory measurements and field surveys.

This is a high-priority adapter candidate for GGE soil, water-composition, air-quality and field-survey observations. A future adapter should map source observations without losing the originating Thing/Location, Datastream, Sensor, ObservedProperty, FeatureOfInterest, phenomenon/result time, unit, result-quality and provenance metadata. The exact mapping must be validated against the v2.0 schema and the target server.

The standard being freely available does not make an endpoint's data open. Authentication, rate limits, retention, terms, licences, paging, supported entities and update semantics remain endpoint-operator specific. No live SensorThings server or sample endpoint was queried; the provider is catalogued only.

Reference: [OGC SensorThings API Version 2.0 announcement](https://www.ogc.org/announcement/sensorthings-api-version-2-0-standard/) and [OGC SensorThings API standards page](https://www.ogc.org/standard/sensorthings/).
