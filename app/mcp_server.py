"""Optional GGE Model Context Protocol server (stdio)."""
from mcp.server.fastmcp import FastMCP
from app.services.dev_sdk import sdk_manifest, capacity_manifest
from app.services.evidence_guard import Evidence, assess_claims
from app.services.experiment_engine import enumerate_factorial_design, linear_extrapolation
from app.services.archaeology import provider_catalog, search_archaeology
from app.services.java_runtime import java_runtime_status
from app.services.analytics import profile_table
from app.services.environmental_health import provider_catalog as environmental_health_providers, search_pollution, search_health_indicator, scenario_probability
from app.services.earth_intelligence import catalogue as earth_catalogue, sdg_goals, sdg_observations, weather, geology, usgs_water, detect_patterns, cluster_spatial_points
from app.services.connectivity import connector_catalogue, validate_connector_manifest
from app.services.cbnrm import cbnrm_catalogue, validate_cb_nrm_project
from app.services.fluid_dynamics import FORMULAE as fluid_formulae, dimensionless_groups, divergence_2d
from app.services.geoscience import FORMULAE as geoscience_formulae, HYPOTHESES as geoscience_hypotheses, darcy_flow, water_balance, tectonic_velocity_from_euler_pole
from app.services.reengineering import cycle_blueprint
from app.services.science_processes import scientific_process_catalogue,screen_observations,descriptive_summary
from app.services.device_discovery import discover_local_devices,device_connection_policy
from app.services.temporal_layers import ingest_features,query_features
from app.services.ecological_research import biodiversity_indices,ecological_process_catalogue,feasibility_assessment
from app.services.data_transform import transform_records
from app.services.system_workflow import workflow_catalogue
from app.services.environmental_samples import screen_sample_batch, soil_test_catalogue, water_composition_catalogue, derive_water_chemistry, derive_soil_indicators
from app.services.scientific_knowledge import knowledge_catalogue, search_knowledge

mcp = FastMCP("Global GeoSpatial Engine")

@mcp.tool()
def gge_platform_info() -> dict:
    """Return GGE SDK capabilities and safety boundaries."""
    return {"sdk": sdk_manifest(), "capacity": capacity_manifest()}

@mcp.tool()
def gge_assess_claims(claim_ids: list[str], evidence_records: list[dict]) -> dict:
    """Assess claim-to-source links; unsupported claims are withheld."""
    return assess_claims(claim_ids, [Evidence(**item) for item in evidence_records])

@mcp.tool()
def gge_factorial_design(factors: dict[str, list], max_runs: int = 1000) -> list[dict]:
    """Generate a bounded full-factorial experiment design."""
    return enumerate_factorial_design(factors, max_runs=max_runs)

@mcp.tool()
def gge_linear_extrapolation(x: list[float], y: list[float], future_x: list[float]) -> dict:
    """Fit a simple linear scenario with out-of-range warnings."""
    return linear_extrapolation(x, y, future_x)

@mcp.tool()
def gge_archaeology_providers() -> dict:
    """List archaeological data providers and their verified integration status."""
    return provider_catalog()

@mcp.tool()
def gge_archaeology_search(provider: str, query: str, limit: int = 10,
                           bbox: str | None = None, start_year: int | None = None,
                           stop_year: int | None = None) -> dict:
    """Read-only archaeological discovery. Open Context or Europeana only."""
    return search_archaeology(provider, query, limit=limit, bbox=bbox,
                              start_year=start_year, stop_year=stop_year)

@mcp.tool()
def gge_profile_table(records: list[dict]) -> dict:
    """Profile up to 10,000 tabular JSON records; flags but never deletes outliers."""
    return profile_table(records)

@mcp.tool()
def gge_environmental_health_providers() -> dict:
    """List pollution and public-health data providers with integration status."""
    return environmental_health_providers()

@mcp.tool()
async def gge_pollution_search(country: str | None = None, parameter: str = "pm25", limit: int = 100) -> dict:
    """Read-only OpenAQ search; requires OPENAQ_API_KEY in server environment."""
    return await search_pollution(country=country, parameter=parameter, limit=limit)

@mcp.tool()
async def gge_health_indicator(indicator: str, country: str | None = None, top: int = 100) -> dict:
    """Read-only aggregate WHO GHO indicator query."""
    return await search_health_indicator(indicator=indicator, country=country, top=top)

@mcp.tool()
def gge_scenario_probability(low: float, central: float, high: float, threshold: float,
                             samples: int = 10000, seed: int = 42) -> dict:
    """Bounded triangular Monte Carlo probability of threshold exceedance."""
    return scenario_probability(low=low, central=central, high=high, threshold=threshold,
                                samples=samples, seed=seed)

@mcp.tool()
def gge_earth_intelligence_catalogue() -> dict:
    """List SDG, environmental aspect, legislation and Earth-data providers."""
    return earth_catalogue()

@mcp.tool()
async def gge_sdg_goals() -> dict:
    """Retrieve the current UN SDG goal/target/indicator hierarchy."""
    return await sdg_goals()

@mcp.tool()
async def gge_sdg_observations(indicator: str, area_code: int = 72,
                               start_year: int | None = None, end_year: int | None = None,
                               page_size: int = 100) -> dict:
    """Retrieve SDG observations; Botswana M49 code is 72."""
    return await sdg_observations(indicator, area_code, start_year, end_year, page_size)

@mcp.tool()
async def gge_meteorology_forecast(latitude: float, longitude: float, days: int = 7) -> dict:
    """Retrieve Open-Meteo model forecast for WGS84 coordinates."""
    return await weather(latitude, longitude, days)

@mcp.tool()
async def gge_geological_context(latitude: float, longitude: float) -> dict:
    """Retrieve Macrostrat regional geological map context, not a site investigation."""
    return await geology(latitude, longitude)

@mcp.tool()
async def gge_usgs_hydrology(station_id: str, parameter_code: str | None = None) -> dict:
    """Retrieve USGS water observations; US monitoring locations only."""
    return await usgs_water(station_id, parameter_code)

@mcp.tool()
def gge_pattern_analysis(values: list[float], window: int = 5,
                         z_threshold: float = 2.5, cusum_drift: float = 0.5) -> dict:
    """Detect exploratory time-series anomalies, rolling means and CUSUM signals."""
    return detect_patterns(values, window, z_threshold, cusum_drift)

@mcp.tool()
def gge_spatial_pattern_clusters(points: list[dict], epsilon_km: float = 10.0, min_samples: int = 3) -> dict:
    """Cluster WGS84 point observations using bounded haversine density clustering."""
    return cluster_spatial_points(points, epsilon_km, min_samples)

@mcp.tool()
def gge_connectivity_catalogue() -> dict:
    """List interoperability protocols and candidate external system connectors."""
    return connector_catalogue()

@mcp.tool()
def gge_validate_connector(manifest: dict) -> dict:
    """Validate a connector manifest; does not connect or execute remote operations."""
    return validate_connector_manifest(manifest)

@mcp.tool()
def gge_botswana_cbnrm_catalogue() -> dict:
    """Return Botswana-local CBNRM legal context, resource themes and data model."""
    return cbnrm_catalogue()

@mcp.tool()
def gge_botswana_cbnrm_screen(project: dict) -> dict:
    """Perform an initial CBNRM planning completeness screen, not legal approval."""
    return validate_cb_nrm_project(project)

@mcp.tool()
def gge_fluid_dynamics_formulae() -> dict:
    """Return Navier-Stokes, continuity, stress, energy and dimensionless formulae."""
    return fluid_formulae

@mcp.tool()
def gge_fluid_dimensionless_groups(density: float, velocity: float, length: float,
                                   dynamic_viscosity: float, gravity: float = 9.80665,
                                   surface_tension: float | None = None,
                                   thermal_conductivity: float | None = None,
                                   specific_heat: float | None = None) -> dict:
    """Calculate Reynolds, Froude and optional Weber and thermal Peclet groups."""
    return dimensionless_groups(density=density, velocity=velocity, length=length,
        dynamic_viscosity=dynamic_viscosity, gravity=gravity, surface_tension=surface_tension,
        thermal_conductivity=thermal_conductivity, specific_heat=specific_heat)

@mcp.tool()
def gge_fluid_continuity_check_2d(u_x: list[list[float]], u_y: list[list[float]],
                                  dx: float, dy: float) -> dict:
    """Estimate 2D incompressibility divergence using central differences; not a CFD solver."""
    return divergence_2d(u_x, u_y, dx, dy)


@mcp.tool()
def gge_geoscience_formulae() -> dict:
    """Return plate tectonics, surface-water, groundwater and exchange formulae."""
    return geoscience_formulae

@mcp.tool()
def gge_geoscience_hypotheses() -> dict:
    """Return explicitly labelled, falsifiable research hypotheses, not facts."""
    return {"items": geoscience_hypotheses}

@mcp.tool()
def gge_groundwater_darcy(hydraulic_conductivity: float, area: float, head_drop: float,
                          flow_length: float, effective_porosity: float | None = None,
                          aquifer_thickness: float | None = None) -> dict:
    """Calculate a simplified 1D Darcy-flow screening estimate."""
    return darcy_flow(hydraulic_conductivity, area, head_drop, flow_length,
                      effective_porosity, aquifer_thickness)

@mcp.tool()
def gge_surface_water_balance(precipitation_m3: float, evapotranspiration_m3: float,
                              runoff_out_m3: float, groundwater_out_m3: float = 0,
                              groundwater_in_m3: float = 0, abstraction_m3: float = 0) -> dict:
    """Calculate a stated-period control-volume water balance."""
    return water_balance(precipitation_m3, evapotranspiration_m3, runoff_out_m3,
                         groundwater_out_m3, groundwater_in_m3, abstraction_m3)

@mcp.tool()
def gge_plate_euler_pole_speed(latitude_deg: float, longitude_deg: float,
                               pole_latitude_deg: float, pole_longitude_deg: float,
                               angular_rate_deg_per_myr: float) -> dict:
    """Estimate plate-rotation speed magnitude from an Euler pole; not a full vector."""
    return tectonic_velocity_from_euler_pole(latitude_deg, longitude_deg,
        pole_latitude_deg, pole_longitude_deg, angular_rate_deg_per_myr)

@mcp.tool()
def gge_reengineering_cycle() -> dict:
    """Return gated inspect-test-diagnose-repair-verify re-engineering workflow."""
    return cycle_blueprint()


@mcp.tool()
def gge_scientific_processes() -> dict:
    """Return scientific process stages, QA/QC and reproducibility principles."""
    return scientific_process_catalogue()

@mcp.tool()
def gge_screen_observations(records: list[dict]) -> dict:
    """Validate environmental/sensor observation records without modifying them."""
    return screen_observations(records)

@mcp.tool()
def gge_observation_summary(records: list[dict]) -> dict:
    """Calculate descriptive summaries for fully screened observation batches."""
    return descriptive_summary(records)

@mcp.tool()
def gge_local_device_discovery() -> dict:
    """Passively enumerate locally visible USB/serial devices; never scans networks."""
    return discover_local_devices()

@mcp.tool()
def gge_device_connection_policy() -> dict:
    """Return safe device trust, connection and ingestion requirements."""
    return device_connection_policy()


@mcp.tool()
def gge_ecological_research_catalogue() -> dict:
    """Return ecological research domains, methods and data requirements."""
    return ecological_process_catalogue()

@mcp.tool()
def gge_biodiversity_indices(counts: list[float]) -> dict:
    """Calculate Shannon, Simpson and Pielou indices from species counts."""
    return biodiversity_indices(counts)

@mcp.tool()
def gge_research_feasibility(criteria: list[dict], context: dict | None = None) -> dict:
    """Run an evidence-qualified weighted feasibility screening; not a certification."""
    return feasibility_assessment(criteria, context)

@mcp.tool()
def gge_temporal_map_query(layer: str, start: str | None = None,
                           end: str | None = None, at: str | None = None,
                           limit: int = 5000) -> dict:
    """Query historical intervals or latest-known feature snapshot at a given time."""
    return query_features(layer, start, end, at, limit)

@mcp.tool()
def gge_transform_data(records: list[dict], operations: list[dict]) -> dict:
    """Apply bounded, allowlisted deterministic transformations to tabular records."""
    return transform_records(records, operations)

@mcp.tool()
def gge_java_runtime_status() -> dict:
    """Detect optional Java runtime; does not install or execute Java programs."""
    return java_runtime_status()

if __name__ == "__main__":
    mcp.run(transport="stdio")


@mcp.tool()
def gge_system_workflow_catalogue() -> dict:
    """Return the end-to-end GGE project workflow stages and safety gates."""
    return workflow_catalogue()


@mcp.tool()
def gge_soil_test_catalogue() -> dict:
    """List supported soil laboratory analytes and sample/result fields."""
    return soil_test_catalogue()


@mcp.tool()
def gge_water_composition_catalogue() -> dict:
    """List supported water chemistry analytes and sample/result fields."""
    return water_composition_catalogue()


@mcp.tool()
def gge_screen_soil_tests(records: list[dict]) -> dict:
    """Screen structured soil laboratory results for intake completeness and data quality."""
    return screen_sample_batch(records, "soil")


@mcp.tool()
def gge_screen_water_composition(records: list[dict]) -> dict:
    """Screen structured water composition results for intake completeness and data quality."""
    return screen_sample_batch(records, "water")


@mcp.tool()
def gge_scientific_knowledge_catalogue(domain: str | None = None,
                                      kind: str | None = None) -> dict:
    """Browse geoscience and environmental theorems, laws, theories, concepts and models."""
    return knowledge_catalogue(domain=domain, kind=kind)


@mcp.tool()
def gge_scientific_knowledge_search(query: str, domain: str | None = None,
                                   kind: str | None = None, limit: int = 20) -> dict:
    """Search the GGE scientific knowledge index with applicability and limitation notes."""
    return search_knowledge(query, domain=domain, kind=kind, limit=limit)


@mcp.tool()
def gge_derive_soil_indicators(sample: dict) -> dict:
    """Calculate soil texture fraction balance and ESP when reported units support it."""
    return derive_soil_indicators(sample)


@mcp.tool()
def gge_derive_water_chemistry(sample: dict) -> dict:
    """Calculate hardness, SAR and ionic charge-balance screening indices from mg/L results."""
    return derive_water_chemistry(sample)
