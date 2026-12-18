# Archaeology, Heritage and Archaeological Science Integration

Copyright © 2026 ACM Studios Botswana. All Rights Reserved.

Read-only discovery of archaeological sites, fieldwork, reports, artefacts, excavation datasets and spatial/chronological metadata. Discovery results are research leads, not confirmation that a site exists at a stated coordinate or that an artefact is authentic.

## Provider coverage
- Open Context: active JSON-LD/GeoJSON-LD search and record APIs, full-text query, WGS84 bounding boxes, chronological filters and OAI-PMH. Read-only. Item/project rights and coordinate quality must be retained.
- Europeana: Search and Record APIs for digitised cultural heritage. Search API key required; GGE sends it in X-Api-Key header. Rights are item-specific.
- ARIADNE Portal: catalogue discovery across archaeological reports, research papers, datasets, sites, monuments and artefacts. No direct API adapter is claimed in this release.
- tDAR: archaeological digital repository for investigations, reports, images and databases. No direct API adapter is claimed in this release.

## API and MCP
REST:
- GET /api/v1/archaeology/providers
- GET /api/v1/archaeology/search?provider=open_context&q=pottery&limit=10
- Optional Open Context filters: bbox=west,south,east,north (WGS84), start_year and stop_year (BCE negative, CE positive).

MCP tools:
- gge_archaeology_providers
- gge_archaeology_search

MCP search is read-only and bounded. Europeana requires EUROPEANA_API_KEY. Never pass keys in query text or expose them in logs. ARIADNE and tDAR return explicit not-implemented status rather than a fabricated endpoint.

## Data governance
Preserve provider, source URL, retrieval time, dataset/record identifier, rights/attribution, chronology, CRS, coordinate uncertainty, method and original metadata. Archaeological coordinates may be approximate, generalized or deliberately withheld. Protect vulnerable sites, burial places, sacred/Indigenous heritage and looting-sensitive coordinates. Restrict fine-grained coordinates where disclosure could cause harm.

Never treat predictive models, extrapolated settlement, surface anomalies or remote-sensing candidates as confirmed archaeological sites. Label detections as candidates pending qualified field verification and heritage authority approval. Do not encourage unauthorized excavation, metal detecting or removal of cultural objects.

## Sources
- Open Context API: https://opencontext.org/about/services
- Europeana Search API: https://europeana.atlassian.net/wiki/spaces/EF/pages/2385739812/Search
- Europeana API keys: https://www.europeana.eu/en/how-to-register-for-and-manage-an-api-key
- ARIADNE: https://www.ariadne-research-infrastructure.eu/portal/
- tDAR: https://tdar-arch.atlassian.net/wiki/spaces/TDAR/overview

Third-party terms, licences and access controls apply.
