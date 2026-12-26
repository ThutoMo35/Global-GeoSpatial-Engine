"""Spatially explicit, uncertainty-aware ecological scenario modelling.

Input is bounded WGS84 GeoJSON from a survey or an existing GGE temporal layer.
Environmental suitability and stress are transparent scenario assumptions; no
provider data is fetched and no model output is represented as observation.
"""
from __future__ import annotations

import random
from datetime import datetime
from math import exp, isfinite, sqrt
from typing import Any

from shapely.geometry import mapping, shape

from app.services.spatial import geodesic_distance_m
_MAX_PATCHES = 100
_MAX_STEPS = 50
_MAX_RUNS = 200


def _number(props: dict[str, Any], key: str, *, minimum: float | None = None,
            maximum: float | None = None, default: float | None = None) -> float:
    value = props.get(key, default)
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value):
        raise ValueError(f"Each patch requires finite numeric {key}")
    result = float(value)
    if minimum is not None and result < minimum:
        raise ValueError(f"{key} must be >= {minimum}")
    if maximum is not None and result > maximum:
        raise ValueError(f"{key} must be <= {maximum}")
    return result


def _coordinate_count(value: Any) -> int:
    if isinstance(value, (list, tuple)):
        if len(value) >= 2 and all(isinstance(item, (int, float)) and not isinstance(item, bool) for item in value[:2]):
            return 1
        return sum(_coordinate_count(item) for item in value)
    return 0


def _pearson(xs: list[float], ys: list[float]) -> float | None:
    if len(xs) < 3:
        return None
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    vx = sum((x - mx) ** 2 for x in xs)
    vy = sum((y - my) ** 2 for y in ys)
    if vx <= 1e-15 or vy <= 1e-15:
        return None
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys, strict=True)) / sqrt(vx * vy)

_PROVENANCE_FIELDS = (
    "source",
    "observed_at",
    "source_license",
    "method",
    "species_id",
    "response_curve_reference",
    "rainfall_period",
    "temperature_period",
    "vegetation_metric",
    "vegetation_source",
    "vegetation_processing",
)


def _provenance_gaps(
    props: dict[str, Any],
) -> tuple[list[str], dict[str, dict[str, Any]], dict[str, dict[str, str]]]:
    """Check declarations and timestamp syntax; never claim external verification."""
    missing = [key for key in _PROVENANCE_FIELDS
               if not isinstance(props.get(key), str) or not props[key].strip()]
    mismatches: dict[str, dict[str, Any]] = {}
    invalid: dict[str, dict[str, str]] = {}
    observed_at = props.get("observed_at")
    if isinstance(observed_at, str) and observed_at.strip():
        normalized = observed_at.strip()
        if normalized.endswith("Z"):
            normalized = normalized[:-1] + "+00:00"
        try:
            parsed = datetime.fromisoformat(normalized)
        except ValueError:
            invalid["observed_at"] = {"reason": "invalid_iso8601"}
        else:
            if parsed.tzinfo is None or parsed.utcoffset() is None:
                invalid["observed_at"] = {"reason": "timezone_required"}
    expected_units = {
        "rainfall_unit": ("mm",),
        "temperature_unit": ("degC", "°C"),
        "vegetation_support_scale": ("0-1",),
    }
    for key, accepted in expected_units.items():
        value = props.get(key)
        if not isinstance(value, str) or not value.strip():
            missing.append(key)
        elif value.strip() not in accepted:
            mismatches[key] = {"expected": list(accepted), "received": value}
    return missing, mismatches, invalid


def simulate_spatial_ecology(
    feature_collection: dict[str, Any],
    *,
    steps: int = 12,
    step_years: float = 1.0,
    dispersal_fraction: float = 0.1,
    dispersal_distance_m: float = 10000.0,
    disease_mortality: float = 0.25,
    invasive_mortality: float = 0.15,
    monte_carlo_runs: int = 50,
    uncertainty_fraction: float = 0.15,
    seed: int = 42,
    hotspot_threshold: float = 0.6,
) -> dict[str, Any]:
    """Run bounded patch-based population scenarios and return map-ready GeoJSON."""
    if not isinstance(feature_collection, dict) or feature_collection.get("type") != "FeatureCollection":
        raise ValueError("Input must be a GeoJSON FeatureCollection")
    features = feature_collection.get("features")
    if not isinstance(features, list) or not 1 <= len(features) <= _MAX_PATCHES:
        raise ValueError(f"Provide 1..{_MAX_PATCHES} habitat patches")
    if isinstance(steps, bool) or not isinstance(steps, int) or not 1 <= steps <= _MAX_STEPS:
        raise ValueError(f"steps must be 1..{_MAX_STEPS}")
    if isinstance(monte_carlo_runs, bool) or not isinstance(monte_carlo_runs, int) or not 10 <= monte_carlo_runs <= _MAX_RUNS:
        raise ValueError(f"monte_carlo_runs must be 10..{_MAX_RUNS}")
    scalars = {
        "step_years": (step_years, 0.0001, 100),
        "dispersal_fraction": (dispersal_fraction, 0, 0.5),
        "dispersal_distance_m": (dispersal_distance_m, 1, 2_000_000),
        "disease_mortality": (disease_mortality, 0, 1),
        "invasive_mortality": (invasive_mortality, 0, 1),
        "uncertainty_fraction": (uncertainty_fraction, 0, 0.5),
        "hotspot_threshold": (hotspot_threshold, 0, 1),
    }
    for name, (value, low, high) in scalars.items():
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value) or not low <= value <= high:
            raise ValueError(f"{name} must be between {low} and {high}")

    patches: list[dict[str, Any]] = []
    identifiers: set[str] = set()
    total_coordinates = 0
    for index, feature in enumerate(features):
        if not isinstance(feature, dict) or feature.get("type") != "Feature":
            raise ValueError(f"Feature {index} must be a GeoJSON Feature")
        geometry_data = feature.get("geometry")
        if not isinstance(geometry_data, dict):
            raise ValueError(f"Feature {index} must include a GeoJSON geometry object")
        total_coordinates += _coordinate_count(geometry_data.get("coordinates"))
        if total_coordinates > 100000:
            raise ValueError("Total habitat geometry coordinate count cannot exceed 100000")
        try:
            geometry = shape(geometry_data)
        except Exception as exc:
            raise ValueError(f"Feature {index} geometry could not be parsed") from exc
        if geometry.is_empty or not geometry.is_valid or geometry.geom_type not in ("Polygon", "MultiPolygon"):
            raise ValueError(f"Feature {index} must have a valid Polygon or MultiPolygon geometry")
        props = feature.get("properties")
        if not isinstance(props, dict):
            raise ValueError(f"Feature {index} properties must be an object")
        patch_id = str(feature.get("id") or props.get("patch_id") or "").strip()
        if not patch_id or patch_id in identifiers:
            raise ValueError("Every habitat patch needs a unique feature id or patch_id")
        identifiers.add(patch_id)
        min_lon, min_lat, max_lon, max_lat = geometry.bounds
        if not all(isfinite(value) for value in (min_lon, min_lat, max_lon, max_lat)):
            raise ValueError(f"Patch {patch_id} geometry coordinates must be finite")
        if min_lon < -180 or max_lon > 180 or min_lat < -90 or max_lat > 90:
            raise ValueError(f"Patch {patch_id} geometry must use WGS84 longitude/latitude")
        centroid = geometry.representative_point()
        lon, lat = float(centroid.x), float(centroid.y)
        patch = {
            "id": patch_id, "geometry": mapping(geometry), "properties": props,
            "lon": lon, "lat": lat,
            "initial": _number(props, "initial_population", minimum=0, maximum=1e12),
            "capacity": _number(props, "carrying_capacity", minimum=0.000001, maximum=1e12),
            "growth": _number(props, "growth_rate", minimum=0, maximum=5),
            "rainfall": _number(props, "rainfall_mm", minimum=0, maximum=10000),
            "rainfall_optimum": _number(props, "rainfall_optimum_mm", minimum=0, maximum=10000),
            "rainfall_tolerance": _number(props, "rainfall_tolerance_mm", minimum=0.001, maximum=10000),
            "temperature": _number(props, "temperature_c", minimum=-90, maximum=65),
            "temperature_optimum": _number(props, "temperature_optimum_c", minimum=-90, maximum=65),
            "temperature_tolerance": _number(props, "temperature_tolerance_c", minimum=0.001, maximum=100),
            "vegetation": _number(props, "vegetation_support", minimum=0, maximum=1),
            "habitat": _number(props, "habitat_quality", minimum=0, maximum=1, default=1),
            "disease": _number(props, "disease_pressure", minimum=0, maximum=1, default=0),
            "invasive": _number(props, "invasive_pressure", minimum=0, maximum=1, default=0),
        }
        rain_fit = exp(-0.5 * ((patch["rainfall"] - patch["rainfall_optimum"]) / patch["rainfall_tolerance"]) ** 2)
        temp_fit = exp(-0.5 * ((patch["temperature"] - patch["temperature_optimum"]) / patch["temperature_tolerance"]) ** 2)
        patch["suitability"] = max(0.0, min(1.0, patch["habitat"] * patch["vegetation"] * rain_fit * temp_fit))
        (
            patch["provenance_missing"],
            patch["provenance_unit_mismatches"],
            patch["provenance_invalid_fields"],
        ) = _provenance_gaps(props)
        patches.append(patch)

    # Distances are geodesic metres; movement is limited to the declared radius.
    neighbours: list[list[tuple[int, float]]] = [[] for _ in patches]
    for i, source in enumerate(patches):
        for j, target in enumerate(patches):
            if i == j:
                continue
            distance = geodesic_distance_m(source["lon"], source["lat"], target["lon"], target["lat"])
            if distance <= dispersal_distance_m:
                neighbours[i].append((j, max(1.0, distance)))

    rng = random.Random(seed)
    run_final: list[list[float]] = []
    sampled: dict[str, list[float]] = {"growth": [], "disease": [], "invasive": [], "dispersal": []}
    total_initial = sum(p["initial"] for p in patches)

    def one_run(factors: dict[str, float]) -> list[float]:
        population = [p["initial"] for p in patches]
        for _ in range(steps):
            updated: list[float] = []
            for i, patch in enumerate(patches):
                capacity = patch["capacity"] * max(patch["suitability"], 0.01)
                growth = patch["growth"] * factors["growth"] * patch["suitability"]
                disease_loss = patch["disease"] * disease_mortality * factors["disease"]
                invasive_loss = patch["invasive"] * invasive_mortality * factors["invasive"]
                rate = growth * (1.0 - population[i] / capacity) - disease_loss - invasive_loss
                updated.append(max(0.0, population[i] * (1.0 + rate * step_years)))
            moved = updated[:]
            for i in range(len(patches)):
                links = neighbours[i]
                if not links or updated[i] <= 0:
                    continue
                fraction = min(0.5, dispersal_fraction * factors["dispersal"])
                emigrants = updated[i] * fraction
                weights = [patches[j]["suitability"] / distance for j, distance in links]
                weight_total = sum(weights)
                if weight_total <= 0:
                    continue
                moved[i] -= emigrants
                for (j, _), weight in zip(links, weights, strict=True):
                    moved[j] += emigrants * weight / weight_total
            population = moved
        return population

    for _ in range(monte_carlo_runs):
        factors = {key: rng.uniform(1 - uncertainty_fraction, 1 + uncertainty_fraction)
                   for key in sampled}
        for key, value in factors.items():
            sampled[key].append(value)
        run_final.append(one_run(factors))

    results = []
    for i, patch in enumerate(patches):
        values = sorted(run[i] for run in run_final)
        mean_final = sum(values) / len(values)
        p05 = values[max(0, int(0.05 * (len(values) - 1)))]
        p95 = values[min(len(values) - 1, int(0.95 * (len(values) - 1)))]
        initial = patch["initial"]
        mean_change = ((mean_final - initial) / initial * 100) if initial > 0 else None
        decline_probability = sum(1 for value in values if initial > 0 and value < initial * 0.8) / len(values)
        pressure = min(1.0, patch["disease"] * 0.5 + patch["invasive"] * 0.5)
        decline_signal = min(1.0, max(0.0, -((mean_change or 0.0) / 100)))
        risk = min(1.0, max(0.0, 0.4 * (1 - patch["suitability"]) + 0.3 * pressure + 0.3 * decline_signal))
        hotspot = risk >= hotspot_threshold or decline_probability >= 0.5
        properties = {
            **patch["properties"],
            # Preserve the input record's lineage while making every derived
            # feature unambiguously model output, even when returned inline.
            "input_source_type": patch["properties"].get("source_type"),
            "input_observation_status": patch["properties"].get("observation_status"),
            "input_model": patch["properties"].get("model"),
            "source_type": "modelled",
            "model": "GGE spatial patch population scenario v1",
            "modelled_habitat_suitability": round(patch["suitability"], 6),
            "modelled_population_mean": round(mean_final, 6),
            "modelled_population_p05": round(p05, 6),
            "modelled_population_p95": round(p95, 6),
            "modelled_population_change_percent": None if mean_change is None else round(mean_change, 4),
            "probability_decline_over_20_percent": round(decline_probability, 4),
            "modelled_ecological_stress_score": round(risk, 6),
            "modelled_hotspot": hotspot,
            "model_output": True,
            "observation_status": "modelled_not_observed",
            "provenance_metadata_complete": (
                not patch["provenance_missing"]
                and not patch["provenance_unit_mismatches"]
                and not patch["provenance_invalid_fields"]
            ),
            "provenance_missing_fields": patch["provenance_missing"],
            "provenance_unit_mismatches": patch["provenance_unit_mismatches"],
            "provenance_invalid_fields": patch["provenance_invalid_fields"],
        }
        results.append({"type": "Feature", "id": patch["id"], "geometry": patch["geometry"], "properties": properties})

    total_final = [sum(run) for run in run_final]
    sensitivity = {key: _pearson(values, total_final) for key, values in sampled.items()}
    hotspots = [feature for feature in results if feature["properties"]["modelled_hotspot"]]
    return {
        "type": "FeatureCollection", "features": results, "count": len(results),
        "hotspot_count": len(hotspots),
        "hotspots": {"type": "FeatureCollection", "features": hotspots, "count": len(hotspots)},
        "summary": {
            "total_initial_population": total_initial,
            "mean_final_population": sum(total_final) / len(total_final),
            "mean_population_change_percent": None if total_initial <= 0 else
                round((sum(total_final) / len(total_final) - total_initial) / total_initial * 100, 4),
            "patch_count": len(patches), "steps": steps, "step_years": step_years,
            "monte_carlo_runs": monte_carlo_runs, "seed": seed,
            "sensitivity_pearson_correlation": sensitivity,
            "sensitivity_note": "Exploratory correlation of sampled parameter multipliers with total final population; not a causal or variance-based global sensitivity index.",
        },
        "provenance_audit": {
            "required_fields": list(_PROVENANCE_FIELDS) + ["rainfall_unit", "temperature_unit", "vegetation_support_scale"],
            "complete_patch_count": sum(
                1 for patch in patches
                if not patch["provenance_missing"]
                and not patch["provenance_unit_mismatches"]
                and not patch["provenance_invalid_fields"]
            ),
            "incomplete_patch_count": sum(
                1 for patch in patches
                if patch["provenance_missing"]
                or patch["provenance_unit_mismatches"]
                or patch["provenance_invalid_fields"]
            ),
            "invalid_timestamp_patch_count": sum(
                1 for patch in patches if "observed_at" in patch["provenance_invalid_fields"]
            ),
            "metadata_declaration_presence_only": True,
            "observed_at_timestamp_syntax_and_timezone_checked": True,
            "external_source_or_licence_verification_performed": False,
            "note": "Source, licence, method, species and response-reference declarations are presence-checked only. observed_at is additionally checked for ISO-8601 syntax and an explicit timezone. Source authenticity, licence validity, methods and species-response evidence are not independently verified.",
        },
        "provenance": {
            "model": "GGE spatial patch population scenario v1",
            "integration": "bounded discrete-time logistic growth, stress mortality and geodesic dispersal",
            "input_geometry": "WGS84 GeoJSON Polygon/MultiPolygon",
            "environmental_inputs": "Per-patch rainfall, temperature and normalized vegetation-support score supplied by caller or GGE temporal layer.",
            "disease_and_invasive_pressures": "User-supplied 0..1 scenario indices; not pathogen detection.",
            "synthetic_or_observed": "Inputs retain caller provenance; all outputs are modelled, not observed.",
            "limitations": [
                "Single modelled population; no predator-prey coupling, age structure, births/deaths by demographic class or multi-species food web in this spatial module.",
                "No real data provider is queried; rainfall, temperature, vegetation and pressure values must be supplied with provenance.",
                "Dispersal is a distance-limited patch-to-patch scenario, not a calibrated movement kernel or verified ecological corridor.",
                "Rainfall and temperature suitability use user-specified Gaussian response curves; species-specific response curves require evidence.",
                "Monte Carlo ranges represent the configured parameter perturbations, not total environmental or structural uncertainty.",
                "Hotspots are modelled screening signals, not confirmed ecological events or management directives.",
            ],
        },
    }
