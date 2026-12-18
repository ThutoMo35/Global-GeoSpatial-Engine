# Research ingestion security and rights controls

## Provider connector status

The connector implementations in \`app/services/data_connectors.py\` are fixed-host HTTP adapters, not verified production integrations. The catalogue must report \`implemented_not_live_verified\` until GGE has performed an approved endpoint test, recorded the actual response, checked its schema and reviewed the provider's current terms.

Provider access and data rights are separate questions:

- Open-Meteo's free forecast and marine API endpoints are for non-commercial use. The API data are CC BY 4.0, but that data licence does not grant commercial use of the free hosted API. Commercial use requires an appropriate paid/customer endpoint and authorization. GGE's current adapters use the free endpoints, so commercial requests are blocked before network access.
- GBIF records can carry publisher-selected CC0, CC BY or CC BY-NC licences. Retain each occurrence's \`license\`, \`rightsHolder\`, dataset/publisher identity and DOI/citation. A caller-supplied licence string is not verification. GGE currently blocks commercial requests because it has no trusted record-level rights resolver.
- NASA CMR granule discovery is not itself a licence grant. Rights and reuse terms must be resolved against each collection and any third-party components. GGE currently blocks commercial requests because it has no trusted collection-rights resolver.

The connector accepts only \`research_noncommercial\` or \`commercial\` purposes. The former is a caller assertion and does not establish the legal character of the activity. The ambiguous \`internal\` purpose is rejected rather than presumed non-commercial.

Responses are bounded to 10 MiB, redirects are disabled, timeouts are bounded, and GBIF paging is limited to 300 records with the documented 100,000-result search ceiling. The response hash, HTTP metadata, retrieval time, request parameters, provider attribution and available record-level rights summary are retained.

## Archive reader controls

The ZIP shapefile reader:

- accepts one shapefile layer per archive;
- requires matching \`.shx\` and \`.dbf\` sidecars;
- rejects absolute paths, traversal segments, Windows drive paths, backslashes, duplicate case-folded paths, symlinks, special files and encrypted members;
- limits archives to 1,000 entries, 250 MiB per member and 500 MiB expanded total;
- rejects compression ratios above 200:1; and
- extracts validated members individually into a temporary directory, checking the actual extracted byte count rather than trusting ZIP metadata alone.

This is defensive intake, not a malware scanner or a substitute for sandboxing untrusted geospatial parsers. PDF, NetCDF, GeoTIFF, GeoPackage, shapefile and spreadsheet readers still require isolated worker execution, CPU/memory/time limits, dependency patching and access controls before public production exposure.

## Verified external policy references reviewed 17 December 2026

- Open-Meteo free API terms: https://open-meteo.com/en/terms
- Open-Meteo data licence: https://open-meteo.com/en/license
- GBIF occurrence API and paging: https://techdocs.gbif.org/en/openapi/v1/occurrence
- GBIF download format licence and rights-holder fields: https://techdocs.gbif.org/en/data-use/download-formats
- GBIF Data User Agreement, updated 15 September 2026: https://www.gbif.org/terms/data-user
- OpenAQ API rate limits: https://docs.openaq.org/using-the-api/rate-limits
- OGC GeoPackage 1.4.0: https://www.ogc.org/standards/geopackage/

No provider endpoint was contacted by this change. No licence was accepted, and no provider account, secret or paid service was created.


## API quota snapshot

Open-Meteo's published free API terms currently specify up to 10,000 calls/day, 5,000/hour and 600/minute, and restrict the free hosted API to non-commercial use. Its data are CC BY 4.0, which requires attribution and disclosure of modifications. The commercial customer endpoint is a separate service and requires an appropriate plan/authorization; GGE has not configured it. The API's source code is AGPL-3.0, a separate licence from the data.

OpenAQ's free general-use limit is 60 requests/minute and 2,000/hour per API key. GBIF occurrence search is load-dependent rather than a guaranteed fixed-rate service; each page is limited to 300 records and searches are capped at 100,000 records before the asynchronous download API is recommended. These are documentation snapshots, not reserved capacity; inspect response headers and provider documentation before production scheduling.
