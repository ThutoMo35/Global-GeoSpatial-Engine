from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class Geometry(BaseModel):
    model_config = ConfigDict(extra="allow")
    type: str
    coordinates: Any


class GeoJSONFeature(BaseModel):
    model_config = ConfigDict(extra="allow")
    type: Literal["Feature"]
    geometry: Geometry | None
    properties: dict[str, Any] = Field(default_factory=dict)


class GeoJSONFeatureCollection(BaseModel):
    model_config = ConfigDict(extra="allow")
    type: Literal["FeatureCollection"]
    features: list[GeoJSONFeature]


class DatasetProvenance(BaseModel):
    dataset_id: str
    title: str
    source: str
    licence: str
    acquired_at: str | None = None
    published_at: str | None = None
    crs: str = "EPSG:4326"
    units: str | None = None
    is_synthetic: bool = False
    notes: str | None = None


class SpatialSummary(BaseModel):
    feature_count: int
    geometry_types: list[str]
    bbox_wgs84: list[float] | None
    coordinate_reference_system: str = "EPSG:4326"
    validation: str = "passed"
