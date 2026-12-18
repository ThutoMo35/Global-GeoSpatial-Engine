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


# Explicit equivalent weights (mg/L per meq/L); no automatic conversion of stored data.
ION_EQUIVALENT_WEIGHTS = {
    "calcium": 20.039, "magnesium": 12.1525, "sodium": 22.9898,
    "potassium": 39.0983, "bicarbonate": 61.0168, "carbonate": 30.004,
    "chloride": 35.453, "sulphate": 48.03, "nitrate": 62.0049,
}


def _result_map(sample: dict[str, Any]) -> dict[str, dict[str, Any]]:
    results = sample.get("results")
    if not isinstance(results, list):
        raise ValueError("sample results must be a list")
    mapped = {}
    for result in results:
        if not isinstance(result, dict) or not isinstance(result.get("analyte"), str):
            continue
        name = result["analyte"].strip().casefold().replace(" ", "_")
        if name in mapped:
            raise ValueError(f"duplicate analyte result: {name}")
        mapped[name] = result
    return mapped


def derive_water_chemistry(sample: dict[str, Any]) -> dict[str, Any]:
    """Calculate common screening indices only from compatible, explicitly reported units."""
    if not isinstance(sample, dict):
        raise ValueError("sample must be an object")
    results = _result_map(sample)
    derived: dict[str, Any] = {}
    warnings: list[str] = []
    required_mg = {"calcium", "magnesium"}
    if required_mg <= results.keys() and all(results[k].get("unit", "").casefold() == "mg/l" for k in required_mg):
        ca, mg = (float(results[k]["value"]) for k in ("calcium", "magnesium"))
        if ca < 0 or mg < 0 or not isfinite(ca + mg):
            raise ValueError("calcium and magnesium must be finite and non-negative")
        derived["total_hardness_as_caco3_mg_l"] = ca * 2.497 + mg * 4.118
    else:
        warnings.append("Hardness not calculated: calcium and magnesium results in mg/L are both required.")
    cation_names = ("calcium", "magnesium", "sodium", "potassium")
    anion_names = ("bicarbonate", "carbonate", "chloride", "sulphate", "nitrate")
    def meq(names):
        total = 0.0
        used = []
        for name in names:
            item = results.get(name)
            if item is None:
                continue
            if item.get("unit", "").casefold() != "mg/l":
                raise ValueError(f"{name} must be reported in mg/L for ionic calculations")
            value = item.get("value")
            if not _finite_number(value) or value < 0:
                raise ValueError(f"{name} must be finite and non-negative")
            total += float(value) / ION_EQUIVALENT_WEIGHTS[name]
            used.append(name)
        return total, used
    cations, c_used = meq(cation_names)
    anions, a_used = meq(anion_names)
    if len(c_used) >= 2 and len(a_used) >= 2 and cations + anions > 0:
        derived["cation_meq_l"] = cations
        derived["anion_meq_l"] = anions
        derived["charge_balance_error_percent"] = 100 * (cations - anions) / (cations + anions)
        derived["charge_balance_ions_used"] = {"cations": c_used, "anions": a_used}
        warnings.append("Charge-balance error is a laboratory data consistency screen, not proof of analytical validity.")
    else:
        warnings.append("Charge balance not calculated: at least two reported cations and two anions in mg/L are required.")
    if {"sodium", "calcium", "magnesium"} <= results.keys():
        names = ("sodium", "calcium", "magnesium")
        if all(results[k].get("unit", "").casefold() == "mg/l" for k in names):
            vals = {k: float(results[k]["value"]) / ION_EQUIVALENT_WEIGHTS[k] for k in names}
            if any(not isfinite(v) or v < 0 for v in vals.values()):
                raise ValueError("sodium, calcium and magnesium must be finite and non-negative")
            denominator = (vals["calcium"] + vals["magnesium"]) / 2
            if denominator > 0:
                derived["sodium_adsorption_ratio"] = vals["sodium"] / denominator ** 0.5
                warnings.append("SAR is a screening index; irrigation interpretation requires EC, soil properties and local guidance.")
    return {"sample_id": sample.get("sample_id"), "derived": derived, "warnings": warnings,
            "source_results_modified": False, "method": "gge_water_chemistry_indices_v1"}


def derive_soil_indicators(sample: dict[str, Any]) -> dict[str, Any]:
    """Calculate transparent compositional indices where analyte and units are explicit."""
    if not isinstance(sample, dict):
        raise ValueError("sample must be an object")
    results = _result_map(sample)
    derived: dict[str, Any] = {}
    warnings: list[str] = []
    texture = {}
    for analyte in ("sand", "silt", "clay"):
        item = results.get(analyte)
        if item is not None:
            if item.get("unit") not in {"%", "percent"} or not _finite_number(item.get("value")):
                raise ValueError(f"{analyte} must be a finite percentage")
            value = float(item["value"])
            if not 0 <= value <= 100:
                raise ValueError(f"{analyte} percentage must be between 0 and 100")
            texture[analyte] = value
    if len(texture) == 3:
        total = sum(texture.values())
        derived["texture_fraction_total_percent"] = total
        derived["texture_fraction_balance_error_percent"] = total - 100
        warnings.append("Texture fractions are not assigned a textural class; use a recognised classification system and laboratory method.")
    na = results.get("exchangeable_sodium")
    cec = results.get("cation_exchange_capacity")
    if na is not None and cec is not None:
        unit_na = na.get("unit", "").casefold()
        unit_cec = cec.get("unit", "").casefold()
        if unit_na in {"cmol(+)/kg", "cmolc/kg"} and unit_cec in {"cmol(+)/kg", "cmolc/kg"}:
            n, capacity = na.get("value"), cec.get("value")
            if not _finite_number(n) or not _finite_number(capacity) or n < 0 or capacity <= 0:
                raise ValueError("exchangeable sodium must be non-negative and CEC positive")
            derived["exchangeable_sodium_percentage"] = float(n) / float(capacity) * 100
            warnings.append("ESP interpretation requires soil-specific context and applicable guidance; no sodicity class is assigned.")
        else:
            warnings.append("ESP not calculated: exchangeable sodium and CEC must both use cmolc/kg-compatible units.")
    return {"sample_id": sample.get("sample_id"), "derived": derived, "warnings": warnings,
            "source_results_modified": False, "method": "gge_soil_indicators_v1"}
