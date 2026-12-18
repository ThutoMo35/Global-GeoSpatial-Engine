# GGE connectivity and Botswana CBNRM

## Interoperability / extension framework

GGE defines connector contracts for REST/OpenAPI, OGC API Features, EDR, Processes, STAC, WMS/WMTS, WFS, SensorThings, MCP, webhooks, databases and file exchange. Candidate systems include QGIS, GeoServer, ArcGIS, PostGIS, DuckDB, STAC catalogues, sensor platforms, environmental laboratories/LIMS, ERP/CRM, mobile field tools and workflow engines.

Each configured connector must declare identity, protocol, endpoint/local binding, secret reference, capabilities, data mapping, licence, health check, quotas, timeout/retry policy and provenance policy. Connector manifests are validated before implementation. Remote endpoints require HTTPS; credentials cannot be embedded in URLs; private/local/metadata endpoints are blocked; read-only is the default. This registry is not a claim that all candidate systems are connected.

### Extension contract

An adapter should implement: `manifest()`, `health_check()`, `discover()`, `read()`, optional `transform()`, `validate()`, `write()` only when explicitly approved, and `audit_event()`. All data outputs carry source, source_id, retrieved_at, licence, CRS, units, temporal coverage, quality flags and transformation lineage. Adapters run behind bounded timeouts, quotas, payload sizes, retry budgets and per-connector permissions.

### Standards

Prefer OGC API building blocks and STAC for geospatial assets; retain support for established WMS/WFS/WMTS where partner systems require them. SensorThings is the sensor interoperability path. MCP is for tool discovery and controlled tool invocation, not an unrestricted trust boundary. See OGC standards references in the links below.

## Botswana CBNRM locale

The current Botswana legal anchor is the Community Based Natural Resources Management Act, 2025 (Act 18 of 2025), shown by the Botswana e-Laws portal as commencing 12 January 2026. The earlier 2007 CBNRM Policy remains a historical policy reference and should be read with the Act and current subsidiary instruments. The data schema below is a GGE planning/monitoring design, not a claim that each field is a statutory form.

### Local domain modules

- Community institutions: communities, settlements, CBOs, boards/committees, governance, consultations, decisions, grievances and participation.
- Resource tenure and geography: community areas, WMA/CHA, use zones, concessions, rights references, boundaries and validity periods.
- Natural resources: wildlife, habitats, veld products, rangelands, forests, veld fires, water, wetlands, fisheries, biodiversity and cultural heritage.
- Planning: community natural resource management plans, land-use plans, baselines, annual plans, activities, indicators, safeguards and monitoring.
- Enterprise and benefits: community tourism, joint ventures, local employment/procurement, revenues/costs, benefit sharing, aggregated beneficiary groups, audits and financial evidence.
- Outcomes: habitat condition, wildlife trends, grazing pressure, water security, fire/drought resilience, livelihoods, inclusion, youth/women participation and SDG contributions.

### Environmental aspects\nThe expanded EIA aspect register covers: air; climate and meteorology; geology and geohazards; soils and land use; surface water; groundwater; water quality; biodiversity; vegetation, forestry and rangelands; wildlife; wetlands; noise and vibration; light, visual and landscape; waste and hazardous substances; socio-economic livelihoods; community health and safety; occupational health and safety; traffic and transport; cultural, archaeological and palaeontological heritage; land tenure, access and displacement; resource use and energy; disaster risk and resilience; cumulative, induced and transboundary effects; and governance, human rights and environmental justice. This is a scoping checklist, not a claim every aspect is material to every project.\n\n## Data governance

Community data sovereignty is a first-class constraint. Record the authority and purpose for collection, consent/consultation evidence, permitted users, retention and onward sharing. Restrict identifiable membership, financial records and grievances. Generalise or restrict sensitive species, nesting, denning, archaeological and sacred-site locations. Public maps should not expose sensitive locations. Do not infer community consent from the presence of a CBO or a meeting record.

### Screening

The CBNRM project screen checks only initial completeness: project identity, community, district, resource themes, management-plan period and consultation evidence. It does not establish statutory approval, community rights, land tenure, permit validity or legal compliance. Those require authoritative records and human review.

## Sources

- Botswana e-Laws: Community Based Natural Resources Management Act, Act 18 of 2025: https://elaws.gov.bw/principal-legislation/community-based-natural-resources-management/
- FAOLEX: Botswana CBNRM Policy (2007): https://www.fao.org/faolex/en/documents/LEX-FAOC196849/community-based-natural-resources-management-policy-bwa-2007
- OGC STAC: https://www.ogc.org/standards/stac/
- OGC API Features: https://www.ogc.org/standards/ogcapi-features/
- OGC API standards: https://www.ogc.org/standards/
- OGC API Connected Systems: https://docs.ogc.org/is/23-001/23-001.html


## Fluid mechanics reference
The GGE fluid mechanics module includes incompressible and compressible continuity/momentum forms, Newtonian viscous stress, total energy, Fourier heat flux, and dimensionless groups (Re, Fr, We, thermal Pe, CFL). It computes selected dimensionless groups and a finite-difference 2D divergence diagnostic. It does not solve Navier–Stokes; a validated CFD engine requires mesh generation, boundary/initial conditions, discretisation, pressure-velocity coupling, turbulence/constitutive models, convergence checks and validation.


## Geoscience and re-engineering cycle (0.6.2)
The geoscience module documents plate-tectonic kinematics, earthquake moment, stress/strain, surface-water flow and basin balances, Darcy flow, transmissivity, storativity, groundwater flow and surface/subsurface exchange. It includes simplified Darcy discharge, basin water-balance and Euler-pole speed-magnitude calculators. Research hypotheses include explicit tests and falsification criteria and are not represented as established findings. The re-engineering cycle follows inspect → baseline → test → diagnose → prioritise → repair proposal → isolated verification → regression → approval → release/rollback. Automated actions are gated; no autonomous code mutation, merge or deployment is performed.
