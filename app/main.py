from fastapi import FastAPI

from app.api.routes.meta import router as meta_router
from app.api.routes.spatial import router as spatial_router
from app.core.config import settings

app = FastAPI(
    title=settings.service_name,
    version="0.1.0",
    description="Global geospatial intelligence foundation API.",
)

app.include_router(meta_router, prefix=settings.api_prefix)
app.include_router(spatial_router, prefix=settings.api_prefix)


@app.get("/health", tags=["platform"])
def health():
    return {"status": "ok", "service": settings.service_name}
