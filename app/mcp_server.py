"""Optional GGE Model Context Protocol server (stdio)."""
from mcp.server.fastmcp import FastMCP
from app.services.dev_sdk import sdk_manifest, capacity_manifest
from app.services.evidence_guard import Evidence, assess_claims
from app.services.experiment_engine import enumerate_factorial_design, linear_extrapolation
from app.services.archaeology import provider_catalog, search_archaeology
from app.services.java_runtime import java_runtime_status
from app.services.analytics import profile_table
from app.services.environmental_health import provider_catalog as environmental_health_providers, search_pollution, search_health_indicator, scenario_probability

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
def gge_java_runtime_status() -> dict:
    """Detect optional Java runtime; does not install or execute Java programs."""
    return java_runtime_status()

if __name__ == "__main__":
    mcp.run(transport="stdio")
