"""Optional GGE Model Context Protocol server (stdio).

Install the optional SDK with: pip install 'mcp>=1.2,<2'
Run from repository root: python -m app.mcp_server
"""
from mcp.server.fastmcp import FastMCP
from app.services.dev_sdk import sdk_manifest, capacity_manifest
from app.services.evidence_guard import Evidence, assess_claims, abstention_decision
from app.services.experiment_engine import enumerate_factorial_design, linear_extrapolation\nfrom app.services.archaeology import provider_catalog, search_archaeology\nfrom app.services.java_runtime import java_runtime_status

mcp = FastMCP("Global GeoSpatial Engine")


@mcp.tool()
def gge_platform_info() -> dict:
    """Return GGE SDK capabilities and safety boundaries."""
    return {"sdk": sdk_manifest(), "capacity": capacity_manifest()}


@mcp.tool()
def gge_assess_claims(claim_ids: list[str], evidence_records: list[dict]) -> dict:
    """Assess claim-to-source links. Claims without evidence are withheld."""
    records = [Evidence(**item) for item in evidence_records]
    return assess_claims(claim_ids, records)


@mcp.tool()
def gge_factorial_design(factors: dict[str, list], max_runs: int = 1000) -> list[dict]:
    """Generate a bounded full-factorial experiment design."""
    return enumerate_factorial_design(factors, max_runs=max_runs)


@mcp.tool()
def gge_linear_extrapolation(x: list[float], y: list[float], future_x: list[float]) -> dict:
    """Fit a simple linear scenario; returns warnings and flags extrapolated points."""
    return linear_extrapolation(x, y, future_x)


if __name__ == "__main__":
    mcp.run(transport="stdio")
