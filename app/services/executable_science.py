"""Executable, unit-explicit scientific calculation registry.

Only deterministic functions listed in EXECUTABLES can be invoked. Theorems and
models without a validated implementation remain reference_only; no arbitrary
expression evaluation, Python, SQL or shell execution is permitted.
"""
from __future__ import annotations
from math import isfinite
from typing import Any
from app.services.fluid_dynamics import dimensionless_groups
from app.services.geoscience import darcy_flow, water_balance
from app.services.ecological_research import biodiversity_indices
from app.services.quantitative_risk import (
    beta,
    expected_shortfall,
    historical_var,
    maximum_drawdown,
    sharpe_ratio,
    sortino_ratio,
)

REGISTRY = [
 {"id":"GGE-MATH-001","name":"Darcy flow (1D steady)","domain":"hydrogeology","status":"executable","function":"darcy_flow","inputs":{"hydraulic_conductivity":"m/s","area":"m2","head_drop":"m","flow_length":"m"},"outputs":{"darcy_flux_m_s":"m/s","discharge_m3_s":"m3/s"},"assumptions":["homogeneous equivalent conductivity","steady one-dimensional flow","Darcy regime"],"source":"GGE implementation; review assumptions and validate inputs"},
 {"id":"GGE-MATH-002","name":"Catchment water balance","domain":"hydrology","status":"executable","function":"water_balance","inputs":{"precipitation_m3":"m3","evapotranspiration_m3":"m3","runoff_out_m3":"m3","groundwater_out_m3":"m3","groundwater_in_m3":"m3","abstraction_m3":"m3"},"outputs":{"storage_change_m3":"m3"},"assumptions":["same control volume and period","all terms are volumes"],"source":"GGE implementation"},
 {"id":"GGE-MATH-003","name":"Reynolds, Froude, Weber and thermal Peclet groups","domain":"fluid_dynamics","status":"executable","function":"dimensionless_groups","inputs":{"density":"kg/m3","velocity":"m/s","length":"m","dynamic_viscosity":"Pa.s"},"outputs":{"Re":"1","Fr":"1","We":"1 (optional)","Pe_heat":"1 (optional)"},"assumptions":["positive SI inputs","optional properties supplied together"],"source":"GGE implementation"},
 {"id":"GGE-MATH-004","name":"Shannon, Simpson and Pielou biodiversity indices","domain":"ecology","status":"executable","function":"biodiversity_indices","inputs":{"counts":"non-negative integer abundance array"},"outputs":{"shannon_H":"dimensionless","simpson_1_minus_D":"dimensionless","pielou_evenness":"dimensionless"},"assumptions":["sampling effort and taxonomy must be comparable"],"source":"GGE implementation"},
 {"id":"GGE-MATH-005","name":"Robust median/MAD outlier screening","domain":"statistics","status":"executable","function":"median_mad_screen","inputs":{"values":"finite numeric array"},"outputs":{"median":"input unit","mad":"input unit","outlier_indices":"indices"},"assumptions":["screening threshold is configurable; flags do not delete data"],"source":"GGE implementation"},
 {"id":"GGE-RISK-001","name":"Sharpe ratio","domain":"quantitative_risk","status":"executable","function":"sharpe_ratio","test":"tests/test_quantitative_risk.py::test_sharpe_uses_period_excess_returns_and_sample_volatility","inputs":{"returns":"aligned decimal simple returns","risk_free_rate_per_period":"decimal return per observation","periods_per_year":"integer observations per year"},"outputs":{"sharpe_ratio":"annualised dimensionless ratio"},"assumptions":["sample standard deviation","arithmetic mean excess return","period frequency supplied by caller"],"source":"GGE implementation; historical descriptive metric"},
 {"id":"GGE-RISK-002","name":"Sortino ratio","domain":"quantitative_risk","status":"executable","function":"sortino_ratio","test":"tests/test_quantitative_risk.py::test_sortino_downside_deviation_uses_all_observations","inputs":{"returns":"aligned decimal simple returns","target_return_per_period":"decimal target per observation","periods_per_year":"integer observations per year"},"outputs":{"sortino_ratio":"annualised dimensionless ratio"},"assumptions":["downside deviation is calculated over all observations","target and returns share a period"],"source":"GGE implementation; historical descriptive metric"},
 {"id":"GGE-RISK-003","name":"Maximum drawdown","domain":"quantitative_risk","status":"executable","function":"maximum_drawdown","test":"tests/test_quantitative_risk.py::test_maximum_drawdown_includes_initial_wealth_peak","inputs":{"returns":"ordered decimal simple returns"},"outputs":{"maximum_drawdown":"fraction of prior wealth peak"},"assumptions":["wealth starts at 1.0","no cash flows or fees are inferred"],"source":"GGE implementation"},
 {"id":"GGE-RISK-004","name":"Historical value at risk","domain":"quantitative_risk","status":"executable","function":"historical_var","test":"tests/test_quantitative_risk.py::test_historical_var_uses_linear_empirical_quantile","inputs":{"returns":"aligned decimal simple returns","confidence":"confidence in [0.5,1)"},"outputs":{"value_at_risk_loss":"empirical loss quantile"},"assumptions":["linear empirical quantile of negative returns","historical sample is representative only if caller establishes it"],"source":"GGE implementation; not a forecast"},
 {"id":"GGE-RISK-005","name":"Historical expected shortfall","domain":"quantitative_risk","status":"executable","function":"expected_shortfall","test":"tests/test_quantitative_risk.py::test_expected_shortfall_uses_fractional_tail_weight","inputs":{"returns":"aligned decimal simple returns","confidence":"confidence in [0.5,1)"},"outputs":{"expected_shortfall_loss":"fractional-weight mean of worst tail losses"},"assumptions":["fractional tail observation weights","historical sample is representative only if caller establishes it"],"source":"GGE implementation; not a forecast"},
 {"id":"GGE-RISK-006","name":"Benchmark beta","domain":"quantitative_risk","status":"executable","function":"beta","test":"tests/test_quantitative_risk.py::test_beta_known_linear_relationship","inputs":{"asset_returns":"aligned decimal simple returns","benchmark_returns":"aligned decimal simple returns"},"outputs":{"beta":"sample covariance divided by benchmark sample variance"},"assumptions":["equal-length aligned observations","no risk-free adjustment","benchmark is selected by caller"],"source":"GGE implementation; historical association, not causality"}
]

def _finite(name: str, x: Any) -> float:
    if isinstance(x,bool) or not isinstance(x,(int,float)) or not isfinite(float(x)):
        raise ValueError(f"{name} must be a finite number")
    return float(x)

def median_mad_screen(values: list[float], threshold: float = 3.5) -> dict:
    if not isinstance(values,list) or not values or len(values)>100000:
        raise ValueError("values must contain 1..100000 numbers")
    data=sorted(_finite("value",v) for v in values)
    if isinstance(threshold,bool) or not isinstance(threshold,(int,float)) or not isfinite(float(threshold)) or threshold<=0:
        raise ValueError("threshold must be finite and positive")
    def med(xs):
        n=len(xs); return xs[n//2] if n%2 else (xs[n//2-1]+xs[n//2])/2
    centre=med(data); deviations=[abs(x-centre) for x in data]; mad=med(sorted(deviations))
    flagged=[i for i,x in enumerate(values) if (x != centre if mad==0 else abs(0.67448975*(x-centre)/mad)>threshold)]
    return {"median":centre,"mad":mad,"outlier_indices":flagged,"threshold":float(threshold),
            "method":"modified_z_score_median_absolute_deviation","source_values_modified":False}

def list_algorithms(domain: str | None = None) -> dict:
    entries=[x for x in REGISTRY if domain is None or x["domain"]==domain]
    return {"total":len(entries),"items":entries,
            "execution_policy":"Only explicitly registered deterministic functions execute. Other catalogue theorems/models are reference_only until implemented and validated."}

def execute_algorithm(algorithm_id: str, parameters: dict) -> dict:
    if not isinstance(parameters,dict): raise ValueError("parameters must be an object")
    spec=next((x for x in REGISTRY if x["id"]==algorithm_id),None)
    if spec is None: raise ValueError("Unknown algorithm_id")
    if spec["status"]!="executable": raise ValueError("Algorithm is not executable")
    fn=spec["function"]
    try:
        if fn=="darcy_flow": result=darcy_flow(**parameters)
        elif fn=="water_balance": result=water_balance(**parameters)
        elif fn=="dimensionless_groups": result=dimensionless_groups(**parameters)
        elif fn=="biodiversity_indices": result=biodiversity_indices(**parameters)
        elif fn=="median_mad_screen": result=median_mad_screen(**parameters)
        elif fn=="sharpe_ratio": result=sharpe_ratio(**parameters)
        elif fn=="sortino_ratio": result=sortino_ratio(**parameters)
        elif fn=="maximum_drawdown": result=maximum_drawdown(**parameters)
        elif fn=="historical_var": result=historical_var(**parameters)
        elif fn=="expected_shortfall": result=expected_shortfall(**parameters)
        elif fn=="beta": result=beta(**parameters)
        else: raise ValueError("No registered implementation")
    except TypeError as exc:
        raise ValueError(f"Invalid parameter set for {algorithm_id}: {exc}") from exc
    return {"algorithm":spec,"result":result,"execution":"completed",
            "reproducibility":{"algorithm_id":algorithm_id,"parameters":parameters},
            "warning":"Calculation output is not automatically a validated site-specific scientific conclusion."}
