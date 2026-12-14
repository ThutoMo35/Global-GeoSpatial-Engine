"""Intake validation for laboratory soil tests and water composition results.

Records are screened and retained as original JSON in quarantine. This module does
not certify laboratory results, harmonise units, or infer regulatory compliance.
"""
from __future__ import annotations

from math import isfinite
from typing import Any

COMMON_REQUIRED = {"sample_id", "collected_at", "latitude", "longitude", "results"}
SOIL_REQUIRED = COMMON_REQUIRED | {"soil_depth"}
WATER_REQUIRED = COMMON_REQUIRED | {"water_body", "sample_point"}


def _finite_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and isfinite(float(value))


def screen_sample_batch(records: list[dict[str, Any]], matrix: str) -> dict[str, Any]:
    if matrix not in {"soil", "water"}:
        raise ValueError("matrix must be soil or water")
    if not isinstance(records, list) or not 1 <= len(records) <= 5000:
        raise ValueError("records must contain between 1 and 5000 samples")
    required = SOIL_REQUIRED if matrix == "soil" else WATER_REQUIRED
    seen: set[str] = set()
    outcomes = []
    accepted = 0
    for index, row in enumerate(records):
        reasons: list[str] = []
        if not isinstance(row, dict):
            outcomes.append({"index": index, "status": "quarantined", "reasons": ["record_not_object"]})
            continue
        missing = sorted(required - set(row))
        if missing:
            reasons.append("missing:" + ",".join(missing))
        if not missing:
            if not isinstance(row["sample_id"], str) or not row["sample_id"].strip():
                reasons.append("sample_id_missing")
            if not isinstance(row["collected_at"], str) or not row["collected_at"].strip():
                reasons.append("collected_at_missing")
            for key, low, high in (("latitude", -90, 90), ("longitude", -180, 180)):
                if not _finite_number(row[key]) or not low <= float(row[key]) <= high:
                    reasons.append("invalid_" + key)
            if matrix == "soil" and not isinstance(row["soil_depth"], (str, int, float)):
                reasons.append("invalid_soil_depth")
            if matrix == "water":
                for key in ("water_body", "sample_point"):
                    if not isinstance(row[key], str) or not row[key].strip():
                        reasons.append(key + "_missing")
        results = row.get("results", []) if isinstance(row, dict) else []
        if not isinstance(results, list) or not results:
            reasons.append("results_must_be_non_empty_list")
        else:
            for result_index, result in enumerate(results):
                if not isinstance(result, dict):
                    reasons.append(f"result_{result_index}_not_object")
                    continue
                for key in ("analyte", "value", "unit"):
                    if key not in result:
                        reasons.append(f"result_{result_index}_missing_{key}")
                if "analyte" in result and (not isinstance(result["analyte"], str) or not result["analyte"].strip()):
                    reasons.append(f"result_{result_index}_invalid_analyte")
                if "value" in result and not _finite_number(result["value"]):
                    reasons.append(f"result_{result_index}_invalid_value")
                if "unit" in result and (not isinstance(result["unit"], str) or not result["unit"].strip()):
                    reasons.append(f"result_{result_index}_invalid_unit")
                if "detection_limit" in result and not _finite_number(result["detection_limit"]):
                    reasons.append(f"result_{result_index}_invalid_detection_limit")
        sample_key = str(row.get("sample_id", "")).strip()
        if sample_key and sample_key in seen:
            reasons.append("duplicate_sample_id_in_batch")
        if sample_key:
            seen.add(sample_key)
        if reasons:
            outcomes.append({"index": index, "sample_id": row.get("sample_id"), "status": "quarantined", "reasons": reasons})
        else:
            accepted += 1
            outcomes.append({"index": index, "sample_id": row["sample_id"], "status": "accepted", "reasons": []})
    return {
        "matrix": matrix, "total": len(records), "accepted": accepted,
        "quarantined": len(records) - accepted, "records": outcomes,
        "observations_modified": False,
        "notice": "Intake screening only. Original results and reported units are preserved; no laboratory accreditation, calibration, unit conversion, chemical validity or regulatory compliance is inferred.",
    }


def soil_test_catalogue() -> dict[str, Any]:
    return {
        "matrix": "soil",
        "supported_result_examples": [
            "pH", "electrical_conductivity", "organic_carbon", "organic_matter",
            "total_nitrogen", "available_phosphorus", "exchangeable_potassium",
            "calcium", "magnesium", "sodium", "cation_exchange_capacity",
            "texture_sand_silt_clay", "bulk_density", "moisture_content",
            "trace_metals", "salinity", "sodicity",
        ],
        "sample_metadata": ["sample_id", "collected_at", "latitude", "longitude", "soil_depth", "site_id", "land_use", "laboratory", "method"],
        "result_fields": ["analyte", "value", "unit", "method", "detection_limit", "qualifier", "uncertainty"],
    }


def water_composition_catalogue() -> dict[str, Any]:
    return {
        "matrix": "water",
        "supported_result_examples": [
            "pH", "electrical_conductivity", "total_dissolved_solids", "alkalinity",
            "hardness", "turbidity", "dissolved_oxygen", "temperature",
            "calcium", "magnesium", "sodium", "potassium", "chloride",
            "sulphate", "bicarbonate", "carbonate", "nitrate", "nitrite",
            "ammonia", "phosphate", "fluoride", "iron", "manganese",
            "arsenic", "lead", "cadmium", "mercury",
        ],
        "sample_metadata": ["sample_id", "collected_at", "latitude", "longitude", "water_body", "sample_point", "depth", "laboratory", "method"],
        "result_fields": ["analyte", "value", "unit", "method", "detection_limit", "qualifier", "uncertainty"],
        "notice": "Analyte list is an ingestion vocabulary, not a drinking-water standard or compliance determination.",
    }
