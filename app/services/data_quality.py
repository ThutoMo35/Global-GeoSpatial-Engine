"""Backend data quality and evidence-gap triage; flags never delete or impute."""
from dataclasses import dataclass, asdict
from math import isfinite
from statistics import median
from typing import Iterable


@dataclass(frozen=True)
class OutlierFlag:
    index: int
    value: float
    method: str
    score: float
    reason: str


def detect_outliers(values: Iterable[float], *, method: str = "mad",
                    threshold: float | None = None) -> list[OutlierFlag]:
    data = [float(x) for x in values]
    if any(not isfinite(x) for x in data):
        raise ValueError("Outlier input must contain finite numeric values only.")
    if len(data) < 4:
        return []
    if method == "mad":
        center = median(data)
        mad = median([abs(x - center) for x in data])
        if mad == 0:
            return []
        cutoff = 3.5 if threshold is None else float(threshold)
        return [
            OutlierFlag(i, x, method, 0.67448975 * abs(x-center)/mad,
                        "Modified z-score exceeds threshold.")
            for i, x in enumerate(data)
            if 0.67448975 * abs(x-center)/mad > cutoff
        ]
    if method == "iqr":
        ordered = sorted(data)
        mid = len(ordered)//2
        q1, q3 = median(ordered[:mid]), median(ordered[(len(ordered)+1)//2:])
        spread = q3-q1
        if spread == 0:
            return []
        multiplier = 1.5 if threshold is None else float(threshold)
        lo, hi = q1-multiplier*spread, q3+multiplier*spread
        return [
            OutlierFlag(i, x, method, (lo-x if x < lo else x-hi)/spread,
                        "Value lies outside Tukey fences.")
            for i, x in enumerate(data) if x < lo or x > hi
        ]
    raise ValueError("method must be mad or iqr")


def classify_evidence_gap(*, expected: bool, observed: bool, quality_known: bool,
                          evidence_available: bool, interpretation_available: bool) -> str:
    if observed and quality_known and evidence_available:
        return "covered"
    if observed and not quality_known:
        return "grey"
    if not observed and not evidence_available:
        return "virgin"
    if evidence_available and not interpretation_available:
        return "knowledge_gap"
    if expected and not observed:
        return "data_gap"
    return "not_applicable"


def triage_gaps(records: list[dict]) -> dict:
    results, counts = [], {}
    for record in records:
        status = classify_evidence_gap(
            expected=bool(record.get("expected", True)),
            observed=bool(record.get("observed", False)),
            quality_known=bool(record.get("quality_known", False)),
            evidence_available=bool(record.get("evidence_available", False)),
            interpretation_available=bool(record.get("interpretation_available", False)))
        counts[status] = counts.get(status, 0) + 1
        results.append({"id": str(record.get("id", "")), "status": status})
    return {"counts": counts, "records": results}


def validate_numeric_dataset(values: Iterable[float], *, minimum: int = 1) -> dict:
    raw, numeric, rejected = list(values), [], []
    for i, value in enumerate(raw):
        try:
            number = float(value)
            if not isfinite(number):
                raise ValueError
            numeric.append(number)
        except (TypeError, ValueError):
            rejected.append(i)
    return {
        "received": len(raw), "valid": len(numeric), "rejected_indices": rejected,
        "minimum_met": len(numeric) >= minimum,
        "outliers_mad": [asdict(x) for x in detect_outliers(numeric, method="mad")],
        "outliers_iqr": [asdict(x) for x in detect_outliers(numeric, method="iqr")],
        "automatic_deletion": False,
    }
