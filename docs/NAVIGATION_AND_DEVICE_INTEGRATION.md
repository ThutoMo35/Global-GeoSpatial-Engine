# GGE Navigation and Device Integration

Copyright © 2026 ACM Studios Botswana. All Rights Reserved.

## Product goal

Provide one navigation and field-mapping platform across Android phones/tablets, vehicle head units, dedicated GPS units and survey instruments. A Honda Fit or another vehicle is a host environment, not a guaranteed software target: installation depends on its head-unit OS, available interfaces, regional firmware, display policy and manufacturer permissions.

## Target deployment profiles

1. Android phone/tablet: primary field and driver application; GNSS, offline region packs, voice, route guidance, waypoints, track recording and sync.
2. Android Automotive OS: native in-dash application only on compatible certified head units and distribution channels.
3. Android Auto: companion projection experience subject to category eligibility, driver-distraction policies and host support. It is not a generic unrestricted screen mirror.
4. Apple CarPlay: separate iOS implementation and entitlement/category requirements; not assumed to be a universal map display.
5. Dedicated navigation/GNSS device: import/export GPX, GeoJSON, KML and supported vendor formats; connect via documented USB/Bluetooth/Wi-Fi/serial protocols where supported.
6. Survey equipment: GNSS receivers and total stations via vendor SDK/API or documented NMEA 0183, RTCM/NTRIP, Bluetooth SPP, USB serial, Wi-Fi or file exchange. Instrument-specific protocol and licensing checks are required.
7. Vehicle integration: optional read-only OBD-II/CAN adapter for approved telemetry only. Never issue control commands to steering, braking, throttle, airbags or other safety-critical systems.

## Architecture

- Navigation core: route graph, profile-specific restrictions, turn instructions, map matching, rerouting and route quality.
- Map client: MapLibre-compatible rendering and independently licensed tile/style providers; offline vector/raster packages with attribution and version manifests.
- Routing adapters: self-hostable OSRM/Valhalla/GraphHopper backends and commercial providers behind one interface. Respect each dataset and service licence.
- Position engine: Android fused location/GNSS, external GNSS, NMEA parser, optional IMU/dead-reckoning fusion. Report fix type, age, accuracy estimate and correction state.
- Survey engine: raw observation preservation, antenna height, instrument height, coordinate epoch, datum, geoid model, CRS, units, correction source, fix status and quality flags.
- Sync: offline-first queue, conflict resolution, idempotent upload, signed package manifests and explicit data ownership.
- Device adapters: capability negotiation, connection health, permissions, firmware and protocol versions. No brand assumptions from vehicle make/model alone.

## Positioning and geodesy

- Store global exchange coordinates in WGS84 (EPSG:4326), with explicit axis order.
- Transform to the correct local projected CRS for metric measurements. Botswana UTM 35S (EPSG:32735) is appropriate only where its area-of-use applies; it is not a global default.
- Preserve raw GNSS observations and metadata. Distinguish standalone GNSS, SBAS/DGNSS, RTK float, RTK fixed and post-processed solutions.
- Record horizontal/vertical accuracy, fix age, satellites, dilution-of-precision if available, correction age and antenna reference point.
- Never present consumer GPS as survey-grade. Never advertise centimetre accuracy unless the connected receiver, corrections, datum and field conditions demonstrate it.

## Vehicle and device compatibility

- Honda Fit and other brands: first test the phone/tablet application independently. For in-dash use, inspect the exact model year, head-unit part number, OS/firmware, Android Auto/CarPlay support, USB data capability and regional software. Some factory systems cannot install third-party apps.
- A compatible aftermarket Android head unit may host the app, but compatibility, microphone/GNSS quality, heat, power, sleep behaviour and safe mounting must be tested.
- Dedicated Garmin/Trimble/Leica/Topcon/CHCNAV and other equipment require model-specific compatibility tests; do not imply universal support.
- Provide GPX/GeoJSON/KML and CSV exchange first, then validated device adapters.

## Safety and legal constraints

- Navigation is advisory; driver must obey road signs, local law and actual conditions.
- Do not route through private, restricted, closed, flooded or legally prohibited roads based on incomplete map data.
- Display uncertainty and stale/offline data status. Provide safe fallback when GNSS or network fails.
- Driver UI must minimise interaction and follow Android Auto/CarPlay policies. No typing while moving; voice or passenger setup only where lawful.
- No autonomous vehicle control. No vehicle control over OBD-II/CAN.
- Protect location history; collect only with explicit permission, retention controls and deletion/export functions.

## Data and routing options

- OpenStreetMap-derived road data: ODbL attribution/share-alike obligations; use extracts and a compliant tile/routing deployment rather than overloading public community endpoints.
- MapLibre: open rendering libraries, but map tiles, styles, fonts, sprites and geocoding each have separate licences and hosting costs.
- OSRM, Valhalla and GraphHopper: evaluate self-hosting, country coverage, vehicle profiles, turn restrictions, offline operation, updates and resource requirements.
- Google Navigation SDK: capable Android turn-by-turn integration, but requires a Google Cloud project, enabled service and API key; billing and terms apply. Not a free-by-default dependency.
- Mapbox Navigation SDK: offers routing/navigation and offline capabilities, but requires an account/token and its own pricing and licence review.
- NMEA 0183 / RTCM / NTRIP: support only verified message types and receiver profiles; correction streams may require subscriptions or credentials.

## Delivery phases

1. Web map workspace with MapLibre-style adapter contract, scale, layers, search and route preview.
2. Android field application: offline map packages, GNSS status, waypoints, tracks and GPX/GeoJSON/KML exchange.
3. Routing engine adapters and turn-by-turn guidance, initially phone-hosted.
4. External GNSS survey receiver integration with NMEA and documented vendor protocols; RTK/NTRIP after device tests.
5. Android Auto/Automotive OS and CarPlay only after platform policy and device certification review.
6. Vehicle-specific compatibility matrix and controlled field trials for Honda Fit and other vehicles.

## Acceptance tests

- Correct CRS transformations, axis order, units and datum metadata.
- GNSS stale/fix-loss/poor-accuracy warnings and safe fallback.
- Offline route and map behaviour under network loss.
- Route restrictions, one-way roads, access tags, turn restrictions and rerouting.
- Device disconnect/reconnect, malformed NMEA and unsupported message handling.
- Survey point import/export round trips without coordinate or precision loss.
- Android Auto/CarPlay policy and distraction checks.
- No CAN/OBD write/control capability.
- Battery, heat, storage, memory and long-session tests.


## Provisional factory Honda Fit installation path (vehicle details unknown)

The first deployment is phone-first. Do not assume the factory head unit supports third-party app installation or Android Auto.

### Compatibility decision tree

1. Identify the vehicle model year, market of origin, VIN/chassis family and factory head-unit model/part number. Do not publish the VIN; use it only with an authorised Honda dealer/parts lookup if needed.
2. While parked, inspect the head unit's HOME/Settings menus for Smartphone Connection, Android Auto, Apple CarPlay, USB smartphone connection and registered device lists.
3. Check the exact head-unit manual and the matching regional Honda compatibility documentation. A Fit model-year range alone is insufficient because trims, option packages, markets and replacement units differ.
4. If Android Auto is explicitly supported, connect a compatible Android phone using a known-good USB data cable to the designated smartphone/data USB port. Complete first-time pairing while parked and accept prompts on both devices.
5. If Android Auto is absent, greyed out or fails with a known-good data cable and supported phone, treat factory projection as unsupported until the exact unit is identified. Bluetooth audio is not Android Auto and does not project the GGE map.
6. Install/use GGE on the phone as the fallback. Provide safe mounting, voice prompts and Bluetooth audio where available. Do not mirror the phone using unofficial video adapters or bypass driver-distraction restrictions.
7. Only consider an aftermarket head unit after checking the exact Fit dashboard fascia, wiring harness, antenna adapter, steering-wheel controls, reverse camera, microphone, USB routing, vehicle settings and installer competence. Preserve the original unit and connectors where possible.

### Known official reference examples

Honda's Japanese 2023 Fit owner documentation describes Android Auto and Apple CarPlay smartphone integration. Honda's Fit navigation compatibility table shows that features vary by navigation/head-unit specification. These examples establish that compatible Fit factory systems exist, not that this unidentified vehicle has one. Android Auto's official guidance requires a compatible vehicle/head unit, supported phone and suitable USB connection; regional feature availability can vary.

### First field verification checklist

- Vehicle year, market/import origin and trim recorded.
- Head-unit model/part number and firmware recorded.
- Android Auto / CarPlay menu presence photographed (avoid personal data).
- Designated USB port identified; cable verified for data, not charge-only.
- Phone OS and Android Auto support checked.
- Pairing tested while parked.
- GGE Android Auto category and host policy eligibility confirmed before projection implementation.
- Phone-only GGE mode tested as fallback.
- No vehicle wiring, CAN bus or safety system modification performed during initial compatibility assessment.

Until the vehicle-specific checks pass, set the Honda factory projection adapter state to `unknown`, not `supported` or `unsupported`.


## Compatibility evaluation API

A non-connecting evaluator is available at `POST /api/v1/devices/compatibility/evaluate`. It requires exact vehicle and head-unit identity fields before assessing declared Android Auto, Android Automotive OS, CarPlay, USB-data and external-GNSS capabilities. It never probes, pairs, installs or controls a device. All declarations and evidence references remain unverified and the API always returns `installability_confirmed: false`; manufacturer evidence and a controlled field test are still required.

See [Navigation Compatibility Research](NAVIGATION_COMPATIBILITY_RESEARCH.md) for the current platform, GNSS/RTK/NTRIP, routing-engine, standards, data-rights and model-candidate review.
