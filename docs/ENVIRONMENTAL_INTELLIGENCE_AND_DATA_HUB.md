# GGE Environmental Intelligence and Data Hub

## Scope
This is the cross-domain environmental model for GGE. It extends existing soil/water laboratory intake, water chemistry derivations, ecology indices, geology/hydrology, pollution-health, climate and geospatial research services. The JSON registries are discovery and schema assets; they do not imply every measurement, index, source or connector is operational.

## Environmental domains and measurement system
The complete initial measurement taxonomy is in [environmental_indicators.json](../catalog/environmental_indicators.json). It covers climate and atmosphere; air quality; surface water; groundwater; soil and land degradation; vegetation and ecosystem function; biodiversity and conservation; land cover and terrain; fire; coastal/marine; waste, pollution and industry; and human pressures/resilience.

Measurements must preserve: parameter/analyte, value, unit, method, instrument/sensor, calibration, detection limit, qualifier, uncertainty, sample depth, timestamp/timezone, location, horizontal/vertical datum, source, licence, QA flags and immutable raw payload. For raster bands preserve product/version, band, scale/offset, fill/nodata, pixel size, grid, acquisition time, cloud/shadow/quality masks and parent scene IDs.

## Derived indicator rules
- Vegetation/water/fire: NDVI, EVI, SAVI, NDMI, NDWI, MNDWI, NBR and dNBR. Surface reflectance scaling and QA masking are mandatory.
- Climate: rainfall and temperature anomalies, percent-of-normal, ET0/PET/actual ET, aridity and water-balance indicators. SPI/SPEI require long, seasonally matched series and validated statistical fitting; no simplistic single-image drought label.
- Water: WQI and trophic-state indices must be method/version-specific. SAR and ionic balance require complete ions and explicit mg/L-to-meq/L conversion. Drinking-water conclusions require a named standard, sampling protocol, laboratory quality and parameter-specific limits.
- Soil: texture, pH, EC, SOC stock, CEC, ESP, erosion and degradation. SOC stock requires depth, bulk density and coarse-fragment correction. SoilGrids predictions and uncertainty are not field samples.
- Terrain/hydrology: slope, aspect, curvature, flow direction/accumulation, TWI, drainage density, catchment and flood indices. DEM vertical datum and hydrological conditioning are explicit.
- Biodiversity: Shannon/Simpson/Pielou and richness are available in core; occurrence-based mapping must retain record licence, coordinate uncertainty, taxonomy, observation effort and detectability.
- Air quality: pollutants retain averaging period and units. AQI is tied to a named jurisdiction and version; WHO guideline exceedance is a separate metric.
- Hazards and pressures: fire, flood, drought, erosion, land-cover transition, mining, livestock, settlement and population exposure are combined only with transparent weights, normalisation and sensitivity tests.

## Raster and vector ingestion
The source list is in [environmental_datasets.json](../catalog/environmental_datasets.json). Do not store bulk raster files in Git. Use an object store or local data lake with STAC metadata and immutable source objects; commit only manifests, schemas, checksums and small test fixtures.

Pipeline stages:
1. Discover source collection/product and asset; inspect licence and terms.
2. Select country/AOI, period, resolution and required bands; preserve source-native data.
3. Download with resumable transfer; checksum and retain original.
4. Inspect file signature, archive safety, CRS, geotransform, dimensions, bands, dtype, nodata, scale/offset, units, time coordinates and metadata.
5. QA mask and reject malformed/unsupported assets; never convert nodata to zero.
6. Harmonise to a declared analysis grid only when scientifically appropriate; preserve native CRS and resolution. Reprojection is a derivative with lineage.
7. Compute indicator and zonal summaries; record method, inputs, code version, parameters and uncertainty.
8. Validate against independent station/lab/reference products and spatial/temporal holdouts.
9. Publish only after data-rights and quality gates pass.

Required output formats: GeoTIFF/COG, NetCDF/CF, Zarr, GeoPackage, GeoParquet, GeoJSON, STAC Item/Collection and OGC API Features/Coverages. Keep raster arrays out of ordinary API JSON; return bounded previews, statistics and asset references.

## Botswana coordinate reference handling
Botswana spans WGS 84 UTM zones 34S and 35S:
- EPSG:32734 for 18°E–24°E
- EPSG:32735 for 24°E–30°E (Kanye/Gaborone region). Zone 36S begins at 30°E and is outside Botswana's present national extent.

GGE's Kanye reference implementation uses EPSG:32735. This is not a national universal CRS. Keep WGS84 EPSG:4326 for exchange, choose local UTM by AOI for metre-based local measurements, and use a suitable equal-area projection or geodesic computation for country-wide area/length. Preserve and explicitly transform legacy Arc 1950 UTM (EPSG:20934/20935/20936) and BNGRS02 LO27 (ESRI:112231) only with verified datum operations and transformation grids; do not relabel coordinates.

## Digital map ingestion
Priority map layers: official administrative boundaries and district/local authority boundaries; topographic sheets; geology and mineral occurrence; soil/land capability; boreholes/aquifers/groundwater; river networks, catchments, wetlands, dams and water infrastructure; vegetation/biomes/ecoregions; protected areas, wildlife management areas and community areas; land cover; elevation/contours; roads/rail/airports; buildings/settlements; cadastral/land parcels (restricted/legal verification); mining licences/footprints; waste facilities and contaminated sites; meteorological/hydrological stations; air-quality monitors; fire/flood/drought/erosion hazards; population and infrastructure exposure.

OpenStreetMap/Geofabrik is useful for routable context and infrastructure but is not a legal cadastre or authoritative boundary. Natural Earth is a generalised small-scale base map, not a national survey. OpenBuildingMap combines upstream building sources; preserve upstream lineage and terms. Official Botswana agency data must be acquired from the named custodian and rights cleared before it is called authoritative. Search did not establish an open, complete national download endpoint for all official layers.

## Current implementation boundary and next engineering gates
The current reader can inspect GeoTIFF metadata and NetCDF variable/dimension metadata, but it does not yet expose general raster pixel windows or NetCDF variable values to the analysis engine. The new indicator calculator covers a limited, tested subset of derived metrics; the broader registry is a measurement and implementation roadmap, not a claim that all calculations are already available.

Next gates:
- Implement windowed raster/NetCDF value reads, nodata/scale/offset handling, CRS transforms, COG/NetCDF validation and zonal statistics.
- Add source-specific adapters and credentials only after product-level terms and API policies are checked.
- Acquire and validate a small, bounded Botswana pilot stack: CHIRPS v3, CHIRTS-ERA5, MERRA reference ET from RAMP; Sentinel-2 L2A; Copernicus DEM GLO-30; SoilGrids; ESA WorldCover; HydroSHEDS/HydroRIVERS; JRC Global Surface Water; and Botswana OSM vector extract.
- Add the Copernicus CLMS Global Land Cover 2020 v1 (10 m, global, Sentinel-2, EPSG:4326; DOI `10.2909/602507b2-96c7-47bb-b79d-7ba25e97d0a9`) as a catalogue-verified reference candidate. Its product page marks it validated but says the thematic-accuracy figure is pending update; the listed version has a 2020 temporal extent, so it is not a current annual series. CLMS permits commercial use and redistribution with attribution, disclosure of modifications and no implied EU endorsement. No asset has been downloaded or ingested.
- Add station/lab validation, uncertainty and spatial/temporal holdouts before publishing drought, water, soil or habitat conclusions.
- Integrate official Botswana geology, water, soil, cadastral and topographic map custodians after verifying access and redistribution rights.

## Data acquisition status
At this commit, dataset records are discovery-only unless explicitly marked catalogue-verified. No raster or vector bulk data are claimed downloaded or ingested by this change. This branch adds indicator calculations, source catalogues and ingestion contracts; a separate acquisition execution is required to materialise files in GGE's data lake and validate their contents.


## Verified Botswana digital-map custodians and portals
A deeper source check identified several important national map sources that must be treated as first-class GGE connectors, not merely generic future possibilities:

- **Botswana Geoscience Portal (BGI):** interactive GIS search with map overlays and downloadable data packages/GeoTIFFs. Its themes include geology, geophysics, geochemistry, drill holes, seismic data and publications. The BGI portal requires acceptance of its terms; each downloaded product must retain those terms and product metadata.
- **BGI BoreHive:** borehole catalogue with point locations, reports, drilling and water records. BGI explicitly cautions that records are collected from independent sources and captured as submitted; positional and attribute accuracy must be independently checked before hydrological modelling.
- **BGI Geological Map products:** national updated geological map at 1:1,000,000 and quarter-degree sheet maps at larger scales. GIS MXD and PDF products may be sold or separately licensed; do not assume a public web view grants redistribution rights.
- **Government Department of Surveys and Mapping:** official topographic line maps, thematic maps, orthophotos, aerial photographs, DEMs and geographic data layers are available in hard-copy and digital formats through request. Request authoritative metadata and reuse permissions from the custodian.
- **Water Utilities Corporation ArcGIS FeatureServer:** a public-facing service lists selected boreholes, wellfields, pump stations, valves and water-scheme assets. This is infrastructure context, not a national water-resource inventory; check service access, sensitivity, schema, spatial reference and terms before ingestion.

The corresponding entries are now in catalog/environmental_datasets.json. These portals are discovery/catalogue verified; no claim is made that their entire map inventories have been downloaded. In particular, borehole records should not be treated as verified water levels or aquifer yields without checking original logs and dates.


## Additional climate, soil-moisture, land-cover and terrain sources
The dataset catalogue also includes NASA GPM IMERG precipitation, NASA SMAP soil moisture, MODIS MOD16 evapotranspiration, MODIS MCD12Q1 land cover, NOAA GHCN-Daily station observations, GPCC gridded precipitation, Copernicus Global Land Service, MERIT DEM, JAXA ALOS AW3D30 and Global Mangrove Watch. These provide independent or complementary evidence streams; they are not interchangeable. Use gauge/station validation, sensor QA, time support, resolution and product uncertainty when comparing them.
