"""Deterministic, bounded profiling algorithms for tabular research data."""
from __future__ import annotations
from collections import Counter
from math import isfinite, sqrt
from numbers import Real
from typing import Any

MISSING = (None, "")

def _is_missing(value: Any) -> bool:
    return value is None or (isinstance(value, str) and not value.strip())

def _numeric(values: list[Any]) -> list[float]:
    out=[]
    for value in values:
        if isinstance(value, bool) or not isinstance(value, Real):
            continue
        number=float(value)
        if isfinite(number): out.append(number)
    return out

def _quantile(values: list[float], q: float) -> float | None:
    if not values: return None
    ordered=sorted(values)
    pos=(len(ordered)-1)*q
    lo=int(pos); hi=min(lo+1,len(ordered)-1); frac=pos-lo
    return ordered[lo]*(1-frac)+ordered[hi]*frac

def _mad(values: list[float]) -> tuple[float | None, list[int]]:
    if not values: return None,[]
    median=_quantile(values,0.5)
    deviations=[abs(x-median) for x in values]
    mad=_quantile(deviations,0.5)
    if mad == 0:
        # With zero median absolute deviation, flag values outside the centre.
        return mad,[i for i,x in enumerate(values) if x != median]
    return mad,[i for i,x in enumerate(values) if abs(0.67448975*(x-median)/mad)>3.5]

def _entropy(values: list[Any]) -> float | None:
    if not values: return None
    counts=Counter(map(str,values)); n=len(values)
    from math import log2
    return -sum((count/n)*log2(count/n) for count in counts.values())

def profile_table(records: list[dict[str,Any]], *, max_rows: int=10000, max_columns: int=100) -> dict:
    if not isinstance(records,list) or not records:
        raise ValueError("records must be a non-empty list of objects.")
    if len(records)>max_rows: raise ValueError(f"row limit exceeded ({max_rows}).")
    if any(not isinstance(row,dict) for row in records):
        raise ValueError("every row must be a JSON object.")
    columns=list(dict.fromkeys(key for row in records for key in row))
    if not columns: raise ValueError("records contain no columns.")
    if len(columns)>max_columns: raise ValueError(f"column limit exceeded ({max_columns}).")
    profiles={}
    for column in columns:
        values=[row.get(column) for row in records]
        present=[v for v in values if not _is_missing(v)]
        nums=_numeric(values)
        item={"count":len(values),"missing":len(values)-len(present),
              "missing_rate":(len(values)-len(present))/len(values),
              "distinct":len({str(v) for v in present}),"entropy_bits":_entropy(present)}
        if nums:
            mean=sum(nums)/len(nums)
            mad,outlier_positions=_mad(nums)
            item["numeric"]={"valid_count":len(nums),"mean":mean,"median":_quantile(nums,.5),
                "min":min(nums),"max":max(nums),"q1":_quantile(nums,.25),"q3":_quantile(nums,.75),
                "std_population":sqrt(sum((v-mean)**2 for v in nums)/len(nums)),
                "mad":mad,"robust_outlier_numeric_positions":outlier_positions}
        profiles[str(column)]=item
    row_fingerprints=[repr(sorted((str(k),repr(v)) for k,v in row.items())) for row in records]
    duplicates=len(row_fingerprints)-len(set(row_fingerprints))
    return {"algorithm":"deterministic_tabular_profile_v1","rows":len(records),
      "columns":profiles,"duplicate_rows_after_first":duplicates,
      "limitations":["Numeric positions refer only to finite numeric values in that column, not original row indices.",
      "MAD outliers are flags, not errors; do not auto-delete observations.",
      "Numeric strings are not silently coerced; supply typed numeric JSON values.",
      "This profile does not establish representativeness, validity, causality or source authenticity."],
      "observations_modified":False}
