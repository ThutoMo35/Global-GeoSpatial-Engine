# GGE navigation, positioning, data and model research

**Research reviewed:** 2026-12-19  
**Status:** research and engineering guidance only. No external account was created, no paid service was enabled, no licence was accepted, and no physical device was paired or accessed.

## 1. In-vehicle platform boundaries

### Android Auto

Android Auto is a phone-projection environment, not a generic Android application mirror. A navigation app must use the Android for Cars App Library and the approved navigation category and templates. The current navigation guidance identifies `NavigationTemplate` and `MapWithContentTemplate`; navigation apps must declare the navigation template permission and handle navigation intents. Google Play reviews app-category and driver-distraction requirements. Test with the Android Auto Desktop Head Unit (DHU), then with actual supported vehicles.

### Android Automotive OS (AAOS)

AAOS is an Android operating system running in the vehicle. It is distinct from Android Auto, although a vehicle can support both. A generic Android aftermarket head unit is not automatically AAOS and is not automatically certified for Google Play or Android Auto. Validate the exact OS build, hardware, Google Play availability, category requirements and OEM distribution path.

### Apple CarPlay

CarPlay is a separate iOS integration. Navigation apps require Apple's navigation entitlement (`com.apple.developer.carplay-maps`) and must provide turn-by-turn route guidance. The app must be entitled and provisioned; the presence of a CarPlay-capable display does not grant an app access. CarPlay is only presented when the phone and connected vehicle support it.

### Honda Fit and other vehicles

No Honda Fit compatibility is asserted by this project. A vehicle profile must identify make, model, model year, region, head-unit manufacturer/model/part number, OS and firmware. Projection, USB data and external GNSS support are separate capabilities. A factory system may not permit third-party app installation even if it supports Bluetooth audio or smartphone projection.

GGE now provides a **non-connecting** evaluator at `POST /api/v1/devices/compatibility/evaluate`. It evaluates declared exact head-unit identity and capability fields, reports missing identity, flags contradictory declarations, and always sets `installability_confirmed=false`. Operator-supplied evidence references are not treated as verified. Use phone-first GGE mode until manufacturer documentation, platform eligibility and a controlled parked field test all agree.

## 2. GNSS, RTK, RTCM, NTRIP and survey instruments

- GNSS fix classes must remain distinct: standalone, SBAS, DGNSS, RTK float, RTK fixed and PPK. A receiver advertising RTK capability does not prove that a correction stream is available or that a current fix is fixed.
- Record receiver make/model, firmware, antenna and antenna reference point, antenna height, constellation/frequency support, fix type, correction source, correction age, time, datum/coordinate epoch, geoid model, CRS, horizontal/vertical accuracy and DOP where available.
- NMEA 0183 Version 4.30 is the latest version identified by NMEA's current product page. It is a copyrighted standard; NMEA states that it is available only from NMEA and uses tiered pricing. Its published prices are US$1,150 for NMEA manufacturer members, US$7,500 for Government/Industrial/Testing and US$10,000 for Consumer Electronics; NMEA must verify the correct industry category. Do not reproduce the standard in GGE or claim full compliance from a small sentence parser. No copy was purchased.
- NMEA 2000 is a separate networked marine-electronics interface (current page: Version 3.000 with amendments) whose PGN suite includes GNSS, navigation, environment and engine-related messages. NMEA requires certification for marine-industry NMEA 2000 products. It is not a generic survey-device protocol; do not transmit commands or control/status writes from GGE.
- RTCM SC-104 defines GNSS data and correction message standards. The current RTCM catalogue lists RTCM 10403.4 (Differential GNSS Services, Version 3, November 2024 with Amendment 1; listed at US$340) and RTCM 10410.1 (NTRIP Version 2.0 with Amendment 2, January 12, 2021; listed at US$215). These are paid standards; RTCM also lists a combined NTRIP 1.0/2.0 package from US$345. Message availability and receiver support vary by receiver generation and firmware. Use only documented message profiles; no standards were purchased or accepted in this run.
- NTRIP Version 2.0 is backward-compatible with Version 1.0 according to BKG's developer documentation. NTRIP transports a correction/data stream; it does not provide the correction service itself. Some VRS mountpoints require a client to send an NMEA-GGA message containing approximate receiver coordinates. Treat this as a location disclosure: require explicit user consent, TLS where supported, credential protection and a verified caster privacy/retention policy before any connection.
- **IGS SSR v1.0** is listed by IGS as an open standard for real-time multi-GNSS orbit, clock, DCB, phase-bias and ionospheric corrections. Treat it as a candidate correction format only; receiver, caster and service-provider interoperability has not been verified.
- **RINEX 4.02** is the current IGS receiver-independent exchange format for GNSS observation, navigation and meteorological files. The IGS notes a 2025 editorial review, picosecond observation epoch tagging and new NavIC/GLONASS navigation message support. It is an offline/file-exchange contract, not an NTRIP correction transport, NMEA live stream or total-station command protocol. Keep RINEX import/export separate from real-time receiver adapters.
- USB CDC/serial, Bluetooth SPP/BLE and Wi-Fi are transport choices, not proof of a common instrument protocol. Leica/Trimble/Topcon/Sokkia and other instrument families require model/firmware-specific documented formats or vendor SDK terms; do not reverse-engineer or send control commands by default.
- NTRIP is a transport for GNSS data streams, not a guarantee of correction quality, coverage or permission to use a caster. BKG documents NTRIP v2.0 as backward-compatible with v1.0 and notes that official standards are available from RTCM; correction service terms, regional mountpoint coverage, credentials and quotas must be checked independently.
- Survey-instrument adapters must be specific to manufacturer, model, firmware and documented SDK/protocol. USB, Bluetooth SPP, BLE, Wi-Fi and serial discovery are not permission to pair, open or command a device. Keep read-only default and require operator approval before connection.

## 3. Routing and map stack candidates

| Component | Licence / rights | Engineering notes |
|---|---|---|
| OSRM | BSD-2-Clause software licence | C++/HTTP engine with route, nearest, table, map-matching, trip and tile services. Self-host a version-pinned regional graph; GGE has not validated an Android on-device build. |
| Valhalla | MIT software licence | Tiled hierarchy is designed for constrained memory, regional extracts, partial updates and offline routing; supports multimodal and time-based costing. Treat mobile packaging, local storage, update atomicity and device performance as unproven until GGE tests them. |
| GraphHopper | Apache-2.0 software licence | Java library/server with OSM/GTFS routing, map matching and isochrones. Upstream currently states that offline mobile routing is no longer officially supported; keep it as a server-side candidate unless a separately maintained mobile build passes GGE validation. |
| MapLibre GL JS | BSD-3-Clause software licence | Rendering only; tiles, styles, fonts, sprites, geocoding and routing retain separate rights/terms. |
| OpenStreetMap data | ODbL 1.0 | Attribute OSM and comply with share-alike obligations for a derivative database. |
| OSM public tile server | Separate tile usage policy; best-effort, no SLA | Do not treat tile.openstreetmap.org as a production tile CDN. Use a compliant provider or self-hosted tiles. |

Recommended architecture: keep a provider-neutral route request/response contract and evaluate OSRM and Valhalla as self-hosted regional engines; retain GraphHopper as a server-side alternative, not an assumed offline mobile engine. MapLibre is a renderer, not a router. Keep independently licensed offline vector/raster packages separate from routing graphs, and pin source extract date, region, profile, engine version, graph checksum and OSM attribution in each package manifest. A self-hosted engine avoids a third-party per-request API quota but still has infrastructure, storage, update, coverage and operational costs. Public community demo endpoints are for fair-use testing, not a production SLA. Do not add Google/Mapbox commercial SDKs until account, billing, API terms, quota and data-retention review is approved.

**Fresh upstream check (2026-12-19):** OSRM's upstream README documents Docker-based self-hosting and recommends MLD by default for many deployments; Valhalla's README describes tiled hierarchy as enabling regional extracts, partial updates and offline routing; GraphHopper's current README explicitly says offline routing is no longer officially supported. These are upstream project claims, not GGE device-validation results. GGE has not benchmarked route engines or confirmed Botswana road-network completeness, turn restrictions, address quality, traffic, map-matching accuracy or offline Android/automotive compatibility.

Upstream references: [OSRM repository and licence](https://github.com/Project-OSRM/osrm-backend), [Valhalla repository and licence](https://github.com/valhalla/valhalla), [GraphHopper repository and offline-mobile status](https://github.com/graphhopper/graphhopper), and [MapLibre GL JS](https://github.com/maplibre/maplibre-gl-js).

## 4. Geospatial standards and open data

- **STAC 1.1.0** is an OGC Community Standard for discovery of spatiotemporal assets including satellite imagery, lidar, DEMs, vector data and ML labels. Prefer STAC metadata and asset links for catalog discovery.
- **OGC API - Features 1.0 Core** provides interoperable feature access; its core geometry CRS is WGS 84 with longitude/latitude axis order. Keep CRS explicit and do not silently reinterpret coordinates.
- **GeoParquet 2.0.0** is the current specification surfaced by the project research, but its project page states OGC approval is still pending. Store the exact format version in manifests and validate before adopting it as a canonical exchange format.
- **Copernicus Sentinel data** are provided on a free, full and open basis under the Sentinel Data Legal Notice. Other portal content may have different, including non-commercial, restrictions. General-user quotas are API-specific: the current quota table lists S3 at 2,000 requests/minute, with immediately available data limited to 20 MB/s per connection, four concurrent connections and 12 TB over a rolling 30-day window. After the transfer limit, throughput is reduced and concurrency is restricted. Sentinel Hub separately lists 10,000 requests/month, 300/minute and 10,000 processing units/month; direct COG access lists 50,000 requests/month. Do not apply one interface's quota to OData, STAC, S3, openEO or Sentinel Hub indiscriminately. Build per-provider rate limiters and expose quota state.
- **OpenAQ API v3** requires an API key. The published free general-use limit is 60 requests/minute and 2,000/hour per API key. The service returns 429 when exceeded and exposes rate-limit headers; terms require source attribution and prohibit abandoned perpetual polling. Respect headers and back off rather than retrying continuously. Botswana station coverage has not been checked through the live API in this run.
- **USGS 3DEP** products are free and have no use restrictions, but this is a United States elevation programme; it is not a substitute for Botswana/global elevation coverage.
- **OpenStreetMap** data are globally useful but ODbL applies. Public tile service terms are separate from the data licence.

Coverage and service status must be evaluated by dataset/collection, country, date, resolution, CRS, quality, quota and licence. Catalogue presence is not proof of an operational connector.

## 5. Geospatial AI model candidates (not integrated)

| Model | Published model-card licence | Modalities / approach | GGE assessment |
|---|---|---|---|
| Microsoft Aurora 1.5 (2026) | MIT on the public code/model card; Microsoft asks commercial applicants to contact its team | Earth-system forecasting; expanded 26 surface variables, hourly lead times and probabilistic ensembles; specialised weather, air-pollution and ocean-wave variants. | High-priority atmosphere/marine candidate. Confirm commercial deployment terms with Microsoft, input reanalysis/forecast data rights and Botswana calibration before use. |
| NVIDIA Earth-2 Atlas (released 2026-01-26) | NVIDIA Open Model License (custom terms) | 2.5B-parameter latent-diffusion model; global 0.25° ERA5 forecasting with ensemble generation. | Strong global weather candidate, but review the custom model licence and ERA5/data terms; GPU/server workload, not an in-car model. |
| IBM/NASA Prithvi-EO-2.0 600M-TL | Apache-2.0 on the model card; 2.64 GB weight artefact | Multi-temporal Earth observation; 3D spatiotemporal ViT masked-autoencoder architecture; six-band HLS imagery. | Candidate for land-cover, vegetation, flood and change workflows after band/resolution/region checks. Not a phone/head-unit model. |
| IBM/ESA TerraMind 1.0 base | Apache-2.0 on the model card; 1.53 GB weight artefact | Multimodal EO encoder-decoder; optical, SAR, elevation and other aligned modalities; TerraMesh pretraining. | Strong candidate for multimodal EO tasks. Test missing-modality behaviour, modality harmonisation and Botswana transfer before any use. |
| IBM/NASA Prithvi-WxC-1.0 2300M | CDLA-Permissive-2.0 on the model card; 28.4 GB weight artefact | 2.3B-parameter weather/climate time-series foundation model using MERRA-2 context. | Potential atmosphere/climate candidate, but the distinct CDLA licence and large hardware footprint require separate review. |
| Esri EO-DINO (announced 2026-12-10) | Public model-weight licence not verified in this review | Announced multisensor Earth-observation foundation model spanning aerial, optical and SAR imagery. | Watchlist only. Do not integrate until a public model card, weight access, licence, data rights and reproducible evaluation are available. |

NVIDIA's Earth2Studio framework is Apache-2.0, but its own documentation states that model and data assets retain their providers' individual licences. A model-card licence applies to the named model artefact, not automatically to training datasets, source code, libraries, derived labels, or every hosted inference service. Record separate weights/code/data licences, model revision and checksum before evaluation. No model weights were downloaded or executed in this research run.

### Model-agnostic intelligence architecture

GGE should keep domain workflows independent of any single model vendor or runtime. Each registered algorithm/model should implement a versioned task contract containing task identifier, input/output schemas, units, CRS, spatial and temporal support, required modalities, preprocessing, model revision, weights checksum, hardware/runtime requirements, licence references, provenance and evaluation status.

The registry should support multiple method families rather than routing every problem to a foundation model:

- Statistical and numerical baselines; supervised, unsupervised, semi-supervised, self-supervised, active and transfer learning.
- Deep learning and computer vision for raster, imagery, point-cloud and sensor tasks.
- Geospatial/spatiotemporal learning, graph neural networks and spatial interaction models.
- Bayesian/probabilistic inference, ensembles, uncertainty propagation and calibrated prediction intervals.
- Causal inference with explicit assumptions and confounder/identifiability checks; optimisation with declared objective, constraints and solver diagnostics.
- Knowledge graphs and retrieval-augmented research with source-level citations and evidence grades.
- Agent orchestration with typed tools, least privilege, sandboxing, audit logs, independent verification and human approval.
- Reinforcement learning only in simulation/digital-twin or paper environments until safety, policy and independent validation gates are approved; never use it to control a live vehicle or physical actuator.

A model adapter must be replaceable without changing the domain API. A result should include prediction, units, uncertainty/calibration metadata, provenance, model/version, data lineage, warnings and an abstain/review state. Missing inputs, out-of-domain geography, unsupported sensors or drift should degrade to a documented baseline or human review, not an invented confident answer.

### Required model-evaluation contract

1. Use spatially blocked and temporally blocked validation; never rely only on random pixel splits where adjacent pixels or repeat acquisitions can leak across train/test.
2. Preserve collection IDs, acquisition time, sensor/bands, resolution, CRS, cloud/quality masks, preprocessing, labels and label provenance.
3. Compare a transparent baseline with each foundation model and task-specific model.
4. Report task metrics, confidence intervals, calibration (e.g. reliability curves/Brier score), class imbalance, spatial/temporal generalisation and subgroup performance.
5. Quantify predictive uncertainty; monitor input and residual drift; define abstention and human-review thresholds.
6. Publish model cards, dataset cards, reproducibility manifests, inference hardware requirements and failure cases.
7. Human approval remains required before consequential planning, environmental compliance, public-health or field-safety decisions.

## 6. Engineering state and blockers

Implemented in this PR branch: a static adapter catalogue; passive local USB/serial inventory; GPX/GeoJSON/KML/CSV exchange direction; safety constraints prohibiting CAN/OBD writes and autonomous vehicle control; and the non-connecting exact-profile compatibility evaluator.

Not implemented or not verified: Android phone application, offline routing engine, production tile service, Android Auto/AAOS application, Apple CarPlay entitlement, any Honda Fit head-unit profile, GNSS receiver pairing, NMEA/RTCM parser, NTRIP client/caster account, survey vendor SDK, live device field tests, or deployment-specific routing/data quotas. No provider data API was queried and no vehicle was accessed.

Next engineering sequence: (1) formalise GPX/GeoJSON/KML import/export round-trip tests; (2) implement an offline-first route contract and a self-hosted routing-engine adapter in a test container; (3) add receiver-specific NMEA capability manifests and malformed/stale-fix tests; (4) implement RTCM/NTRIP only after protocol licensing and receiver/caster evidence; (5) build Android phone GNSS UI before car projection; (6) complete platform certification and exact vehicle/head-unit field trials.

## 7. Primary references

- [Android for Cars App Library](https://developer.android.com/training/cars/apps/library)
- [Android navigation app requirements](https://developer.android.com/training/cars/apps/navigation)
- [Android car app quality guidelines](https://developer.android.com/docs/quality-guidelines/car-app-quality)
- [Android Automotive OS overview](https://developer.android.com/training/cars/platforms/automotive-os)
- [Apple CarPlay framework](https://developer.apple.com/documentation/carplay/)
- [Apple CarPlay entitlement preparation](https://developer.apple.com/documentation/carplay/preparing-your-ios-app-for-carplay-development)
- [Apple CarPlay navigation entitlement](https://developer.apple.com/documentation/bundleresources/entitlements/com.apple.developer.carplay-maps)
- [NMEA 0183 Version 4.30, licensing and pricing](https://www.nmea.org/nmea-0183.html)
- [NMEA 2000 Version 3.000 and certification/licensing](https://www.nmea.org/nmea-2000.html)
- [BKG NTRIP protocol and developer documentation](https://igs.bkg.bund.de/ntrip/)
- [BKG NTRIP protocol overview and v1/v2 compatibility](https://igs.bkg.bund.de/ntrip/about)
- [RTCM published standards and purchase catalogue](https://www.rtcm.org/publications)
- [International GNSS Service formats and standards (RINEX 4.02)](https://igs.org/formats-and-standards/)
- [OSRM](https://github.com/Project-OSRM/osrm-backend)
- [Valhalla](https://valhalla.github.io/valhalla/)
- [GraphHopper](https://github.com/graphhopper/graphhopper)
- [MapLibre GL JS](https://github.com/maplibre/maplibre-gl-js)
- [OpenStreetMap copyright and ODbL](https://www.openstreetmap.org/copyright)
- [OpenStreetMap tile usage policy](https://operations.osmfoundation.org/policies/tiles/)
- [OGC STAC](https://www.ogc.org/standards/stac/)
- [OGC API - Features](https://www.ogc.org/standards/ogcapi-features/)
- [GeoParquet specification project](https://github.com/opengeospatial/geoparquet)
- [Copernicus Data Space terms](https://dataspace.copernicus.eu/terms-and-conditions)
- [Copernicus Data Space quotas and interface-specific limits](https://documentation.dataspace.copernicus.eu/Quotas.html)
- [OpenAQ rate limits and response headers](https://docs.openaq.org/using-the-api/rate-limits)
- [USGS 3DEP](https://www.usgs.gov/3d-elevation-program)
- [Microsoft Aurora 1.5 research release](https://www.microsoft.com/en-us/research/blog/aurora-1-5-extending-open-foundation-models-for-weather-and-earth-system-applications/)
- [Microsoft Aurora commercial-use FAQ](https://www.microsoft.com/en-us/research/project/aurora-forecasting/faq/)
- [Aurora model card and MIT licence](https://huggingface.co/microsoft/aurora)
- [NVIDIA Earth-2 Atlas model card and licence](https://huggingface.co/nvidia/atlas-era5)
- [NVIDIA Earth2Studio framework and asset-licence guidance](https://github.com/NVIDIA/earth2studio)
- [Esri EO-DINO announcement, 2026-12-10](https://www.esri.com/arcgis-blog/products/arcgis-enterprise/geoai/eo-dino-esri-earth-observation-foundation-model)
- [Prithvi-EO-2.0 model card](https://huggingface.co/ibm-nasa-geospatial/Prithvi-EO-2.0-600M-TL)
- [TerraMind 1.0 base model card](https://huggingface.co/ibm-esa-geospatial/TerraMind-1.0-base)
- [Prithvi-WxC-1.0 model card](https://huggingface.co/ibm-nasa-geospatial/Prithvi-WxC-1.0-2300M)


## Research update — 2026-12-16

### GPX, GeoJSON and KML exchange

The new GGE exchange profile implements a bounded subset rather than claiming full standards conformance. GPX 1.1 distinguishes routes (ordered waypoints) from tracks (segments); its schema specifies element order, including the placement of `extensions` before `rtept` or `trkseg`. GGE preserves route-vs-track identity and emits the extension in schema order. GPX exposes `ele` and a separate `geoidheight`; the GGE adapter does not infer a vertical transformation from `ele`.

RFC 7946 GeoJSON uses WGS 84 longitude/latitude ordering; the optional third coordinate is ellipsoidal height. OGC KML 2.3 defines a vertical datum of WGS 84 EGM96 geoid and `altitudeMode` changes how the coordinate is interpreted. GGE therefore preserves GPX and KML vertical observations as source-tagged properties, does not copy them into GeoJSON Z, and rejects 3D GeoJSON export to GPX/KML without a verified datum transformation.

Standards:
- [RFC 7946 — The GeoJSON Format](https://www.rfc-editor.org/rfc/rfc7946)
- [Topografix GPX 1.1 schema documentation](https://www.topografix.com/GPX/1/1/)
- [OGC KML 2.3 standard](https://portal.ogc.org/files/12-007r2)

### Android raw GNSS capability

Android's current developer documentation says raw GNSS measurement support is mandatory on Android 10/API 29 and later, but individual fields remain optional and chipset-dependent. Pseudorange, pseudorange rate, navigation messages, AGC, ADR/carrier phase and multi-frequency support must be checked per device. Android 11/API 30 adds `GnssAntennaInfo` for model-specific phase-centre and signal-gain characteristics. This supports a capability-driven adapter, not a blanket claim that every Android device supplies RTK-grade carrier phase. Device-specific capture and ground-truth testing remain mandatory.

- [Android Raw GNSS Measurements](https://developer.android.com/develop/sensors-and-location/sensors/gnss)

### Vehicle UI policy

Android for Cars guidance limits screen information, actions and task depth to reduce driver distraction; GGE's vehicle interface should therefore expose only essential navigation content, short flows and saved destinations. CarPlay support is not automatic: Apple requires the matching entitlement, provisioning profile and approval for the supported app type before the app appears in CarPlay. Honda Fit compatibility remains unresolved until exact regional head-unit model, part number, OS and firmware are identified and field-tested.

- [Android for Cars — driver tasks and distraction](https://developers.google.com/cars/design/create-apps/apps-for-drivers/design-tasks)
- [Apple — Preparing your iOS app for CarPlay development](https://developer.apple.com/documentation/carplay/preparing-your-ios-app-for-carplay-development)

### Offline map rights

The current OpenStreetMap tile policy prohibits bulk downloading, pre-seeding, tile archives and offline download features on `tile.openstreetmap.org`. It requires visible attribution, identifiable User-Agent and caching rules. GGE must use self-hosted tiles or a provider that explicitly permits offline packages; ODbL data rights do not grant unlimited rights to the public tile service.

- [OpenStreetMap tile usage policy](https://openstreetmap.github.io/owg-website/policies/tiles/)

### Earth-observation model candidate

GeoCore-9B (NeurIPS 2026) is a 9.24B BF16 generative EO model with text/GSD/coordinate conditioning and 256x256 RGB optical inputs. Its model repository declares Apache-2.0 weights, but Git-10M training data are CC BY-NC-ND 4.0 and the model card states (re)training on that data is non-commercial. Regional coverage is described as uneven. It remains a research watchlist item pending legal review, weight/checksum verification, hardware benchmarking and spatial/temporal evaluation. Synthetic imagery must never be treated as a real observation or ground truth.

- [GeoCore-9B model card and licence notes](https://github.com/KAIST-VICLab/GeoCore-9B/blob/main/huggingface/README.md)

### Implementation boundary

The navigation exchange API does not calculate routes, fetch tiles, connect to GNSS, parse NMEA/RTCM, connect to NTRIP, pair survey instruments or communicate with vehicles. No external data API, correction caster, vendor SDK, app store or vehicle was accessed. No licence was accepted, no secret changed and no paid resource was enabled.


### Routing and map-rendering engine release review

Versions checked against upstream release pages on 2026-12-16:

| Component | Latest release observed | Software licence | GGE relevance and constraints |
|---|---|---|---|
| OSRM | 26.11.0 (2026-11-01) | BSD-2-Clause | Fast car/bicycle/foot routing, nearest, table, map matching and trip APIs. Release 26.7.3 added `surface=laterite` handling to car/bicycle profiles, potentially useful for Botswana rural-road modelling; local OSM tagging and routing penalties still require field validation. |
| Valhalla | 3.9.3 (2026-11-17) | MIT | Tiled hierarchical graph, multi-modal/time-dependent costing and regional tile extracts support an offline-first design. Verify extract update, memory, turn-cost and narrative behaviour on Botswana/SADC data. |
| GraphHopper | 11.0 (2026-10-14) | Apache-2.0 | Java library/server, custom models, map matching and newer navigation/public-transport features. Confirm the exact distribution and any optional commercial web-service terms separately from the open-source engine. |
| MapLibre GL JS | 6.22.0 (published 2026-12-10) | BSD-3-Clause | Candidate map renderer for browser/WebView; renderer licence does not grant tile/data rights and does not replace native Android Auto/CarPlay app compliance. |

Upstream references:
- [OSRM releases](https://github.com/Project-OSRM/osrm-backend/releases) and [OSRM licence](https://github.com/Project-OSRM/osrm-backend/blob/master/LICENSE.TXT)
- [Valhalla releases](https://github.com/valhalla/valhalla/releases), [Valhalla licence](https://github.com/valhalla/valhalla) and [Valhalla offline/tiled architecture](https://valhalla.github.io/valhalla/)
- [GraphHopper releases](https://github.com/graphhopper/graphhopper/releases) and [GraphHopper Apache-2.0 licence](https://github.com/graphhopper/graphhopper)
- [MapLibre GL JS releases](https://github.com/maplibre/maplibre-gl-js/releases) and [BSD-3-Clause licence](https://github.com/maplibre/maplibre-gl-js/blob/main/LICENSE.txt)

**Provisional architecture recommendation:** keep the GGE route-provider contract engine-neutral. Benchmark Valhalla first for offline, multi-modal and regional extracts; benchmark OSRM for fast road routing and map matching; retain GraphHopper as a Java/custom-model alternative. Do not select a production engine until the same Botswana/SADC extracts, vehicle profiles, laterite/graded-road scenarios, turn restrictions, ferry/border crossings, pedestrian routes and offline update workflows pass a reproducible route-quality benchmark. No engine was downloaded, built, or queried in this run.


## Android raw GNSS, car projection and offline data formats — 2026-12-16

Android's official raw-GNSS guidance states that raw measurements are mandatory on devices running Android 10/API 29 or later. That does not mean every measurement field is present: accumulated delta range/carrier phase, multi-frequency data and other fields depend on the chipset and OEM implementation. GGE must inspect runtime measurement capabilities and report actual fix quality rather than infer RTK readiness from Android version or phone brand.

Android Auto navigation and point-of-interest apps use the Android for Cars App Library and its driver-optimised templates. Navigation map templates require the application to draw its own map. Android Automotive OS is a separate in-vehicle operating system; Android Auto projection support does not prove AAOS installation compatibility.

Apple's current CarPlay navigation entitlement is com.apple.developer.carplay-maps and is intended for apps providing turn-by-turn route guidance. Entitlement availability and app review remain separate from head-unit compatibility. No CarPlay entitlement or Android Auto category approval is held by GGE.

Offline data formats:
- PMTiles v3 is a single-file tile archive. The specification is public domain/CC0 where applicable; reference implementations are BSD-3-Clause. The tile content has separate licence terms.
- OGC GeoPackage 1.4.0 is an OGC encoding standard for vector features, raster tile matrix sets, imagery tiles and non-spatial tables in SQLite. It is a useful exchange/container candidate, not a routing graph format.
- MapLibre GL JS exposes a custom resource protocol API and PMTiles integration. It is a rendering path, not an alternative to native Android Auto/AAOS or CarPlay compliance.
- Valhalla graph tiles remain engine-specific. A PMTiles archive or GeoPackage must not be treated as a routable graph without a compatible engine graph and verified restrictions.

No phone GNSS measurements were collected, no vehicle projection was attempted, no caster or survey instrument was contacted, and no data package was downloaded in this review.

References:
- [Android raw GNSS measurements](https://developer.android.com/develop/sensors-and-location/sensors/gnss)
- [Android Auto navigation and POI app guidance](https://developers.google.com/cars/design/android-auto/apps/nav-apps)
- [Android for Cars App Library](https://developer.android.com/design/ui/cars/guides/foundations/cal)
- [Apple CarPlay navigation entitlement](https://developer.apple.com/documentation/bundleresources/entitlements/com.apple.developer.carplay-maps)
- [PMTiles v3 specification](https://github.com/protomaps/PMTiles/blob/main/spec/v3/spec.md)
- [IGS SSR and RINEX formats](https://www.igs.org/formats-and-standards/)
- [RTCM published standards](https://www.rtcm.org/rtcm-standards)
- [NMEA 0183 pricing and licensing](https://www.nmea.org/nmea-0183.html)
- [NMEA 2000 certification requirements](https://www.nmea.org/nmea-2000.html)
- [OGC GeoPackage 1.4.0](https://www.ogc.org/standards/geopackage/)


## Research update — 2026-12-20

### Android Auto and Android Automotive OS: separate release targets

Google's current Android for Cars documentation describes the `androidx.car.app` library and its driver-optimised templates for navigation, point-of-interest, IoT and weather categories. Android Auto is a phone-projection environment; Android Automotive OS (AAOS) is an operating system in the vehicle. Although templated app code and resources can largely be reused, Google requires a separate AAOS build and the applicable AAOS distribution track. A generic Android head unit is not thereby an AAOS device, and Android Auto support does not prove that an app can be installed on the vehicle.

GGE should maintain separate capability records for phone projection, native AAOS installation, supported template/category, host version, OEM distribution restrictions and app-review status. Do not mark a vehicle compatible from make/model alone.

Official references:
- [Android for Cars App Library](https://developer.android.com/training/cars/apps/library)
- [Android Automotive OS templated-app build requirements](https://developer.android.com/training/cars/apps/automotive-os)
- [Android for Cars distribution requirements](https://developer.android.com/training/cars/distribute)
- [Android navigation app requirements](https://developer.android.com/training/cars/apps/navigation)

### CarPlay entitlement gate

Apple's current developer guidance states that a CarPlay integration is part of an existing iOS app and requires the appropriate entitlement and provisioning profile. If an app does not have a supported CarPlay entitlement, iOS does not show it in the CarPlay environment. Apple's navigation category is intended for turn-by-turn driving guidance and upcoming manoeuvre information. Entitlement approval and vehicle/head-unit compatibility are separate gates; neither can be inferred from the other.

References:
- [Preparing an iOS app for CarPlay](https://developer.apple.com/documentation/carplay/preparing-your-ios-app-for-carplay-development)
- [CarPlay navigation app type](https://developer.apple.com/documentation/carplay/navigation-apps)

### GNSS protocol and standards rights

- NMEA's official page identifies NMEA 0183 Version 4.30 (published December 2023) as the latest version on that page. NMEA states that the full interface standard is copyrighted and available only from NMEA; it also warns that many online sentence explanations are old or inaccurate. GGE may implement only a clearly documented, receiver-specific subset supported by lawful documentation and must not claim full NMEA 0183 conformance without the licensed standard and conformance evidence.
- RTCM lists RTCM 10410.1, NTRIP Version 2.0 with Amendment 2 dated 12 January 2021, as a paid publication (US$215 on the reviewed catalogue page). The published description identifies HTTP/1.1 transport, chunked transfer encoding, improved headers, sourcetable filtering and RTSP communication. No copy was purchased or accepted.
- BKG's public NTRIP documentation says Version 2.0 is backward-compatible with Version 1.0. NTRIP is a transport for GNSS streams, not a correction service, coverage guarantee or licence to use a caster. Mountpoint availability, correction formats, account credentials, fees, geographic coverage, rate limits, privacy and retention must be independently checked with each service provider.
- A receiver reporting RTK capability is not proof of a valid RTK-fixed solution. Preserve fix class, correction age, receiver/antenna identity, datum, coordinate epoch, geoid model and reported horizontal/vertical uncertainty. A stale or absent correction stream must not silently retain a previous fixed status.

References:
- [NMEA 0183 Version 4.30 and copyright notice](https://www.nmea.org/nmea-0183.html)
- [RTCM 10410.1 NTRIP Version 2.0 with Amendment 2](https://rtcm.myshopify.com/products/rtcm-10410-1-standard-for-networked-transport-of-rtcm-via-internet-protocol-ntrip-version-2-0-with-amendment-2-january-12-2021)
- [BKG NTRIP developer documentation](https://igs.bkg.bund.de/ntrip/)

### OGC API Features and Africa data discovery

OGC's current standards catalogue lists OGC API — Features Part 1 and Part 2 version 1.0.1, Part 3 Filtering version 1.0.0, and Part 5 / OGC API — Common Part 3 Schemas version 1.0.0. Part 1 Core uses WGS 84 longitude/latitude for its core geometry representation; Part 2 addresses other CRSs by reference. GGE adapters must inspect collection metadata and declared CRS rather than assume every endpoint returns the same axis order or coordinate system. An open API standard does not grant rights to the underlying dataset.

Digital Earth Africa documents a public STAC endpoint at `https://explorer.digitalearth.africa/stac/` and public S3 access to its hosted products. Its documentation does not establish a universal request quota for all products or access paths; do not interpret public access as unlimited service. Check product-specific licences, asset coverage, temporal completeness, S3 costs/egress where applicable and provider terms before ingestion. No raster asset was downloaded or queried for this update.

References:
- [OGC API — Features standards and versions](https://www.ogc.org/standards/ogcapi-features/)
- [OGC API — Features approved specifications](https://github.com/opengeospatial/ogcapi-features)
- [Digital Earth Africa STAC download and streaming guide](https://docs.digitalearthafrica.org/en/latest/sandbox/notebooks/Frequently_used_code/Downloading_data_with_STAC.html)
- [Digital Earth Africa direct data access](https://docs.digitalearthafrica.org/en/latest/platform_tools/direct_access.html)

### Verification boundary

This is a documentation and policy update only. No CarPlay entitlement was requested, no Android car app was built or distributed, no NMEA/RTCM standard was purchased, no caster was contacted, no receiver or survey instrument was paired, no live STAC request or raster download was performed, and no Honda Fit head unit was inspected. Device and service compatibility remain unverified.
