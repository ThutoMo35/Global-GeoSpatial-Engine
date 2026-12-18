import logging
import time
import uuid
from pathlib import Path

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from fastapi.staticfiles import StaticFiles

from app.api.routes.documents import router as documents_router
from app.api.routes.meta import router as meta_router
from app.api.routes.spatial import router as spatial_router
from app.api.routes.sdk import router as sdk_router
from app.api.routes.archaeology import router as archaeology_router
from app.api.routes.analytics import router as analytics_router
from app.api.routes.environmental_health import router as environmental_health_router
from app.api.routes.earth_intelligence import router as earth_intelligence_router
from app.api.routes.connectivity import router as connectivity_router
from app.api.routes.cbnrm import router as cbnrm_router
from app.api.routes.fluid_dynamics import router as fluid_dynamics_router
from app.api.routes.geoscience import router as geoscience_router
from app.api.routes.reengineering import router as reengineering_router
from app.api.routes.science import router as science_router
from app.api.routes.devices import router as devices_router
from app.api.routes.temporal_maps import router as temporal_maps_router
from app.api.routes.ecology import router as ecology_router
from app.api.routes.data_transform import router as data_transform_router
from app.api.routes.workflow import router as workflow_router
from app.api.routes.knowledge import router as knowledge_router
from app.api.routes.research import router as research_router
from app.api.routes.research_uploads import router as research_uploads_router
from app.api.routes.scientific_core import router as scientific_core_router
from app.api.routes.navigation import router as navigation_router
from app.api.routes.images import router as images_router
from app.api.routes.environmental_indicators import router as environmental_indicators_router
from app.api.routes.system_operations import router as system_operations_router
from app.api.routes.data_workspace import router as data_workspace_router
from app.api.routes.governance import router as governance_router, bind_application as bind_governance_application
from app.api.routes.hardware import router as hardware_router
from app.api.routes.hazards import router as hazards_router
from app.api.routes.planetary_health import router as planetary_health_router
from app.core.config import settings
from app.core.stabilizer import runtime_diagnostics
from app.services.hardware_compatibility import hardware_profile
from app.core.errors import (
    http_exception_handler,
    unhandled_exception_handler,
    validation_exception_handler,
)
from app.core.middleware import SecurityHeadersMiddleware

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)

app = FastAPI(
    title=settings.service_name,
    version="0.7.0",
    description="Global geospatial intelligence foundation API.",
    docs_url="/docs" if settings.environment != "production" else None,
    redoc_url="/redoc" if settings.environment != "production" else None,
)
bind_governance_application(app)
# Detect the server/container once; downstream workloads can share this bounded budget.
app.state.hardware_profile = hardware_profile()
app.state.resource_budget = app.state.hardware_profile["resource_budget"]

app.add_middleware(SecurityHeadersMiddleware)
app.add_exception_handler(StarletteHTTPException, http_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(Exception, unhandled_exception_handler)


@app.middleware("http")
async def request_audit_logging(request, call_next):
    """Emit bounded operational request logs without headers, bodies or query strings."""
    request_id = getattr(request.state, "request_id", None) or request.headers.get("X-Request-ID") or str(uuid.uuid4())
    request.state.request_id = request_id
    started = time.perf_counter()
    status_code = 500
    try:
        response = await call_next(request)
        status_code = response.status_code
        return response
    finally:
        elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
        logging.getLogger("gge.http").info(
            "request_id=%s method=%s path=%s status=%s duration_ms=%s",
            request_id, request.method, request.url.path, status_code, elapsed_ms,
        )

app.include_router(meta_router, prefix=settings.api_prefix)
app.include_router(spatial_router, prefix=settings.api_prefix)
app.include_router(documents_router, prefix=settings.api_prefix)
app.include_router(sdk_router, prefix=settings.api_prefix)
app.include_router(archaeology_router, prefix=settings.api_prefix)
app.include_router(analytics_router, prefix=settings.api_prefix)
app.include_router(environmental_health_router, prefix=settings.api_prefix)
app.include_router(earth_intelligence_router, prefix=settings.api_prefix)
app.include_router(connectivity_router, prefix=settings.api_prefix)
app.include_router(cbnrm_router, prefix=settings.api_prefix)
app.include_router(fluid_dynamics_router, prefix=settings.api_prefix)
app.include_router(geoscience_router, prefix=settings.api_prefix)
app.include_router(reengineering_router, prefix=settings.api_prefix)
app.include_router(science_router, prefix=settings.api_prefix)
app.include_router(devices_router, prefix=settings.api_prefix)
app.include_router(temporal_maps_router, prefix=settings.api_prefix)
app.include_router(ecology_router, prefix=settings.api_prefix)
app.include_router(data_transform_router, prefix=settings.api_prefix)
app.include_router(workflow_router, prefix=settings.api_prefix)
app.include_router(knowledge_router, prefix=settings.api_prefix)
app.include_router(research_router, prefix=settings.api_prefix)
app.include_router(research_uploads_router, prefix=settings.api_prefix)
app.include_router(scientific_core_router, prefix=settings.api_prefix)
app.include_router(navigation_router, prefix=settings.api_prefix)
app.include_router(images_router, prefix=settings.api_prefix)
app.include_router(environmental_indicators_router, prefix=settings.api_prefix)
app.include_router(system_operations_router, prefix=settings.api_prefix)
app.include_router(data_workspace_router, prefix=settings.api_prefix)
app.include_router(governance_router, prefix=settings.api_prefix)
app.include_router(hardware_router, prefix=settings.api_prefix)
app.include_router(hazards_router, prefix=settings.api_prefix)
app.include_router(planetary_health_router, prefix=settings.api_prefix)


@app.get("/health/live", tags=["platform"])
def liveness():
    return {"status": "alive", "service": settings.service_name}


@app.get("/health", tags=["platform"])
def health():
    diagnostics = runtime_diagnostics()
    return {"status": diagnostics["status"], "service": settings.service_name}


@app.get("/health/ready", tags=["platform"])
def readiness():
    diagnostics = runtime_diagnostics()
    if not diagnostics["ready"]:
        from fastapi import HTTPException
        raise HTTPException(status_code=503, detail="Required local application resources are unavailable.")
    return {"status": "ready", "service": settings.service_name}


_FRONTEND = Path(__file__).resolve().parents[1] / "frontend"
if _FRONTEND.is_dir():
    app.mount("/", StaticFiles(directory=_FRONTEND, html=True), name="frontend")
