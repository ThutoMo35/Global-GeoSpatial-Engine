"""Spatial and temporal ecological scenario API."""
from datetime import datetime
from typing import Any, Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, model_validator

from app.services.ecological_research import biodiversity_indices, ecological_process_catalogue, feasibility_assessment
from app.services.predator_prey import simulate_predator_prey
from app.services.spatial_ecology import simulate_spatial_ecology
from app.services.temporal_layers import ingest_features, query_features

router = APIRouter(prefix="/ecology", tags=["ecological-research"])


class DiversityRequest(BaseModel):
    counts: list[float] = Field(min_length=1, max_length=10000)


class FeasibilityRequest(BaseModel):
    criteria: list[dict[str, Any]] = Field(min_length=1, max_length=30)
    context: dict[str, Any] = Field(default_factory=dict)


class PredatorPreyRequest(BaseModel):
    model: Literal["classical", "logistic_holling_ii"] = "classical"
    initial_prey: float = Field(ge=0, le=1e12)
    initial_predators: float = Field(ge=0, le=1e12)
    duration: float = Field(gt=0, le=100000)
    time_step: float = Field(gt=0, le=100000)
    prey_growth_rate: float = Field(gt=0, le=100)
    attack_rate: float = Field(gt=0, le=100)
    predator_mortality: float = Field(gt=0, le=100)
    conversion_efficiency: float = Field(gt=0, le=100)
    carrying_capacity: float | None = Field(default=None, gt=0, le=1e12)
    handling_time: float = Field(default=0, ge=0, le=100000)


def _validate_timezone_aware(value: str, field: str) -> None:
    """Reject ambiguous timestamps before temporal reads or model-output writes."""
    normalized = value[:-1] + "+00:00" if value.endswith("Z") else value
    try:
        parsed = datetime.fromisoformat(normalized)
    except ValueError as exc:
        raise ValueError(f"{field} must be a valid ISO-8601 timestamp with timezone") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{field} must include a timezone offset")


class SpatialEcologyRequest(BaseModel):
    feature_collection: dict[str, Any] | None = None
    input_layer: str | None = Field(default=None, min_length=1, max_length=100)
    as_of: str | None = None
    steps: int = Field(default=12, ge=1, le=50)
    step_years: float = Field(default=1.0, gt=0, le=100)
    dispersal_fraction: float = Field(default=0.1, ge=0, le=0.5)
    dispersal_distance_m: float = Field(default=10000, gt=0, le=2000000)
    disease_mortality: float = Field(default=0.25, ge=0, le=1)
    invasive_mortality: float = Field(default=0.15, ge=0, le=1)
    monte_carlo_runs: int = Field(default=50, ge=10, le=200)
    uncertainty_fraction: float = Field(default=0.15, ge=0, le=0.5)
    seed: int = Field(default=42, ge=0, le=2147483647)
    hotspot_threshold: float = Field(default=0.6, ge=0, le=1)
    persist_output: bool = False
    output_layer: str = Field(default="ecology_model_outputs", min_length=1, max_length=100)
    scenario_time: str | None = None

    @model_validator(mode="after")
    def validate_source_and_persistence(self):
        if (self.feature_collection is None) == (self.input_layer is None):
            raise ValueError("Supply exactly one of feature_collection or input_layer")
        if self.input_layer:
            if not self.as_of:
                raise ValueError("as_of is required when reading a temporal input layer")
            _validate_timezone_aware(self.as_of, "as_of")
        elif self.as_of:
            raise ValueError("as_of is only valid when input_layer is supplied")
        if self.persist_output:
            if not self.scenario_time:
                raise ValueError("scenario_time with timezone is required when persist_output is true")
            _validate_timezone_aware(self.scenario_time, "scenario_time")
        if self.persist_output and self.input_layer == self.output_layer:
            raise ValueError("Modelled outputs must use a separate temporal layer from their input layer")
        return self


@router.get("/processes")
def processes():
    return ecological_process_catalogue()


@router.post("/diversity")
def diversity(payload: DiversityRequest):
    try:
        return biodiversity_indices(payload.counts)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/feasibility")
def feasibility(payload: FeasibilityRequest):
    try:
        return feasibility_assessment(payload.criteria, payload.context)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/predator-prey/simulate")
def predator_prey(payload: PredatorPreyRequest):
    try:
        return simulate_predator_prey(**payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/spatial/simulate")
def spatial_ecology(payload: SpatialEcologyRequest):
    try:
        source = payload.feature_collection
        if payload.input_layer:
            source = query_features(payload.input_layer, at=payload.as_of)["features"]
            source = {"type": "FeatureCollection", "features": source}
        result = simulate_spatial_ecology(
            source,
            steps=payload.steps,
            step_years=payload.step_years,
            dispersal_fraction=payload.dispersal_fraction,
            dispersal_distance_m=payload.dispersal_distance_m,
            disease_mortality=payload.disease_mortality,
            invasive_mortality=payload.invasive_mortality,
            monte_carlo_runs=payload.monte_carlo_runs,
            uncertainty_fraction=payload.uncertainty_fraction,
            seed=payload.seed,
            hotspot_threshold=payload.hotspot_threshold,
        )
        if payload.persist_output:
            stamp = datetime.fromisoformat(payload.scenario_time.replace("Z", "+00:00")).isoformat()
            persisted = []
            for feature in result["features"]:
                persisted.append({
                    **feature,
                    "properties": {
                        **feature["properties"],
                        "observed_at": stamp,
                        "scenario_time": stamp,
                        "source_type": "modelled",
                        "model": "GGE spatial patch population scenario v1",
                    },
                })
            result["persistence"] = ingest_features(
                payload.output_layer, persisted, "modelled:gge-spatial-ecology-v1"
            )
        else:
            result["persistence"] = {"stored": False, "reason": "persist_output was not requested"}
        return result
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
