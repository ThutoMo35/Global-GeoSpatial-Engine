"""Local development/SDK capability registry with explicit resource ceilings."""
from dataclasses import dataclass, asdict


@dataclass(frozen=True)
class CapacityProfile:
    max_request_bytes: int = 10_485_760
    max_batch_records: int = 10_000
    max_combinatoric_results: int = 1_000
    max_raster_pixels: int = 25_000_000
    max_concurrent_jobs: int = 2
    max_job_seconds: int = 300
    max_memory_mb: int = 1024
    max_upload_bytes: int = 10_485_760
    max_model_context_tokens: int = 16_000
    max_agent_steps: int = 12
    max_tool_calls_per_task: int = 20
    max_retries: int = 2
    max_extrapolation_horizon: int = 12
    max_spatial_features: int = 100_000
    max_api_requests_per_minute: int = 60


def sdk_manifest() -> dict:
    return {
        "name": "Global GeoSpatial Engine SDK",
        "api_version": "v1",
        "capabilities": [
            "spatial_validation", "evidence_assessment", "bounded_combinatorics",
            "factorial_designs", "linear_scenario_extrapolation", "capacity_profiles",
            "archaeological_discovery", "optional_java_runtime_status", "robust_tabular_profiling", "pollution_data_discovery", "public_health_indicator_access", "scenario_probability_analytics", "sdg_indicator_access", "environmental_aspect_register", "environmental_law_index", "meteorology_forecasts", "geological_context", "hydrology_provider_access", "time_series_pattern_recognition", "spatial_density_clustering", "external_system_connectivity", "connector_manifest_validation", "mcp_tool_interoperability", "ogc_stac_sensor_things_interoperability", "botswana_cb_nrm_planning", "community_resource_governance", "community_benefit_monitoring", "fluid_mechanics_formulae", "navier_stokes_equations", "dimensionless_flow_analysis", "incompressibility_diagnostics", "plate_tectonics", "surface_hydrology", "groundwater_hydrogeology", "water_balance", "reengineering_cycle", "scientific_process_workflows", "sensor_data_quality_control", "observation_ingestion", "local_usb_serial_device_discovery", "device_connection_policy", "temporal_map_layers", "historical_spatial_backfill", "ecological_research", "biodiversity_indices", "evidence_scored_feasibility", "tabular_data_manipulation", "deterministic_data_transformations",
        ],
        "mcp": {"transport": "stdio", "optional_dependency": "mcp",
                "tools": ["gge_platform_info", "gge_assess_claims",
                          "gge_factorial_design", "gge_linear_extrapolation", "gge_archaeology_providers",
                          "gge_archaeology_search", "gge_java_runtime_status", "gge_profile_table", "gge_environmental_health_providers", "gge_pollution_search", "gge_health_indicator", "gge_scenario_probability", "gge_earth_intelligence_catalogue", "gge_sdg_goals", "gge_sdg_observations", "gge_meteorology_forecast", "gge_geological_context", "gge_usgs_hydrology", "gge_pattern_analysis", "gge_spatial_pattern_clusters", "gge_connectivity_catalogue", "gge_validate_connector", "gge_botswana_cbnrm_catalogue", "gge_botswana_cbnrm_screen", "gge_fluid_dynamics_formulae", "gge_fluid_dimensionless_groups", "gge_fluid_continuity_check_2d", "gge_geoscience_formulae", "gge_geoscience_hypotheses", "gge_groundwater_darcy", "gge_surface_water_balance", "gge_plate_euler_pole_speed", "gge_reengineering_cycle", "gge_scientific_processes", "gge_screen_observations", "gge_observation_summary", "gge_local_device_discovery", "gge_device_connection_policy", "gge_ecological_research_catalogue", "gge_biodiversity_indices", "gge_research_feasibility", "gge_temporal_map_query", "gge_transform_data"]},
        "safety": {"vehicle_control": False, "unverified_claims": "withhold",
                   "external_side_effects": "disabled_by_default"},
    }


def capacity_manifest(profile: CapacityProfile | None = None) -> dict:
    return {"profile": asdict(profile or CapacityProfile()),
            "warning": "These are initial software guardrails, not measured hardware maxima. Tune only after load tests."}
