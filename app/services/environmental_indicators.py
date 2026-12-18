"""Deterministic environmental indicator calculations.

Inputs must already be harmonised to compatible units and quality-screened.
These functions calculate indices; they do not validate source measurements.
"""
from __future__ import annotations
from math import isfinite, sqrt
from typing import Any

INDICATORS = [
 {"id":"ndvi","domain":"vegetation","name":"Normalized Difference Vegetation Index","formula":"(NIR-RED)/(NIR+RED)","inputs":{"nir":"surface reflectance","red":"surface reflectance"},"unit":"1","range":[-1,1],"caveat":"Use atmospherically corrected reflectance and cloud/shadow QA."},
 {"id":"evi","domain":"vegetation","name":"Enhanced Vegetation Index","formula":"2.5*(NIR-RED)/(NIR+6*RED-7.5*BLUE+1)","inputs":{"nir":"surface reflectance","red":"surface reflectance","blue":"surface reflectance"},"unit":"1","range":None,"caveat":"Use reflectance scaled to physical reflectance; formula constants assume unitless reflectance."},
 {"id":"ndmi","domain":"vegetation_water","name":"Normalized Difference Moisture Index","formula":"(NIR-SWIR1)/(NIR+SWIR1)","inputs":{"nir":"surface reflectance","swir1":"surface reflectance"},"unit":"1","range":[-1,1],"caveat":"Sensor band definitions and atmospheric correction matter."},
 {"id":"nbr","domain":"fire_ecology","name":"Normalized Burn Ratio","formula":"(NIR-SWIR2)/(NIR+SWIR2)","inputs":{"nir":"surface reflectance","swir2":"surface reflectance"},"unit":"1","range":[-1,1],"caveat":"dNBR requires pre-fire minus post-fire NBR and a locally appropriate severity interpretation."},
 {"id":"ndwi_mcg","domain":"surface_water","name":"McFeeters NDWI","formula":"(GREEN-NIR)/(GREEN+NIR)","inputs":{"green":"surface reflectance","nir":"surface reflectance"},"unit":"1","range":[-1,1],"caveat":"Can confuse built-up surfaces and some wet soils; validate water masks."},
 {"id":"mndwi","domain":"surface_water","name":"Modified NDWI","formula":"(GREEN-SWIR1)/(GREEN+SWIR1)","inputs":{"green":"surface reflectance","swir1":"surface reflectance"},"unit":"1","range":[-1,1],"caveat":"Thresholds vary by sensor, season and surface."},
 {"id":"savi","domain":"vegetation","name":"Soil Adjusted Vegetation Index","formula":"(1+L)*(NIR-RED)/(NIR+RED+L)","inputs":{"nir":"surface reflectance","red":"surface reflectance","L":"soil adjustment factor"},"unit":"1","range":None,"caveat":"L is user-supplied and must be documented."},
 {"id":"rainfall_anomaly_z","domain":"climate","name":"Rainfall standardized anomaly","formula":"(observed-baseline_mean)/baseline_population_sd","inputs":{"observed":"mm per period","baseline_mean":"mm per matching period","baseline_sd":"mm per period"},"unit":"standard deviations","range":None,"caveat":"Baseline must be seasonally matched and period/units identical; zero SD is undefined."},
 {"id":"rainfall_percent_normal","domain":"climate","name":"Rainfall percent of normal","formula":"100*observed/baseline_mean","inputs":{"observed":"mm per period","baseline_mean":"mm per matching period"},"unit":"%","range":None,"caveat":"A climatological normal requires a stated reference period and seasonal matching."},
 {"id":"aridity_ratio","domain":"climate_water","name":"Precipitation to potential evapotranspiration ratio","formula":"precipitation/potential_evapotranspiration","inputs":{"precipitation":"mm per same period","pet":"mm per same period"},"unit":"1","range":None,"caveat":"Not interchangeable with aridity classifications that use long-term climatological means."},
 {"id":"temperature_anomaly","domain":"climate","name":"Temperature anomaly","formula":"observed_temperature-baseline_temperature","inputs":{"observed":"degC or K","baseline":"same unit and seasonal period"},"unit":"degC or K difference","range":None,"caveat":"Use same temporal aggregation, reference period and unit."},
 {"id":"soil_texture_balance","domain":"soil","name":"Soil texture fraction balance","formula":"sand+silt+clay","inputs":{"sand":"%","silt":"%","clay":"%"},"unit":"%","range":[98,102],"caveat":"Balance check only; classification requires a declared texture triangle system."},
 {"id":"water_ionic_balance_error","domain":"water_quality","name":"Major-ion charge balance error","formula":"100*(sum_cations-sum_anions)/(sum_cations+sum_anions)","inputs":{"cations":"meq/L","anions":"meq/L"},"unit":"%","range":None,"caveat":"Requires complete major ions converted to milliequivalents per litre."},
 {"id":"shannon_diversity","domain":"biodiversity","name":"Shannon diversity","formula":"-sum(p_i*ln(p_i))","inputs":{"counts":"non-negative species abundance counts"},"unit":"nats","range":None,"caveat":"Sampling effort, detectability and taxonomic resolution affect comparability."}
]

def catalogue() -> dict[str, Any]:
    return {"version":"1.0.0","indicators":INDICATORS,"policy":"Calculation registry only. Inputs must have source provenance, quality flags, temporal support, CRS and harmonised units."}

def _number(values: dict[str, Any], key: str) -> float:
    value=values.get(key)
    if isinstance(value,bool) or not isinstance(value,(int,float)) or not isfinite(float(value)):
        raise ValueError(f"{key} must be a finite number")
    return float(value)

def _ratio(a: float,b: float,name: str) -> float:
    denominator=a+b
    if denominator == 0: raise ValueError(f"{name} denominator is zero")
    return (a-b)/denominator

def calculate(indicator_id: str, values: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(values,dict): raise ValueError("values must be an object")
    if indicator_id=="ndvi": result=_ratio(_number(values,"nir"),_number(values,"red"),"ndvi")
    elif indicator_id=="ndmi": result=_ratio(_number(values,"nir"),_number(values,"swir1"),"ndmi")
    elif indicator_id=="nbr": result=_ratio(_number(values,"nir"),_number(values,"swir2"),"nbr")
    elif indicator_id=="ndwi_mcg": result=_ratio(_number(values,"green"),_number(values,"nir"),"ndwi")
    elif indicator_id=="mndwi": result=_ratio(_number(values,"green"),_number(values,"swir1"),"mndwi")
    elif indicator_id=="evi":
        nir,red,blue=(_number(values,k) for k in ("nir","red","blue"))
        den=nir+6*red-7.5*blue+1
        if den==0: raise ValueError("evi denominator is zero")
        result=2.5*(nir-red)/den
    elif indicator_id=="savi":
        nir,red,L=(_number(values,k) for k in ("nir","red","L"))
        den=nir+red+L
        if den==0: raise ValueError("savi denominator is zero")
        result=(1+L)*(nir-red)/den
    elif indicator_id=="rainfall_anomaly_z":
        obs,mean,sd=(_number(values,k) for k in ("observed","baseline_mean","baseline_sd"))
        if sd<=0: raise ValueError("baseline_sd must be greater than zero")
        result=(obs-mean)/sd
    elif indicator_id=="rainfall_percent_normal":
        obs,mean=(_number(values,k) for k in ("observed","baseline_mean"))
        if mean<=0: raise ValueError("baseline_mean must be greater than zero")
        result=100*obs/mean
    elif indicator_id=="aridity_ratio":
        p,pet=(_number(values,k) for k in ("precipitation","pet"))
        if pet<=0: raise ValueError("pet must be greater than zero")
        result=p/pet
    elif indicator_id=="temperature_anomaly":
        result=_number(values,"observed")-_number(values,"baseline")
    elif indicator_id=="soil_texture_balance":
        result=sum(_number(values,k) for k in ("sand","silt","clay"))
    elif indicator_id=="water_ionic_balance_error":
        cat,ani=(_number(values,k) for k in ("cations","anions"))
        if cat+ani<=0: raise ValueError("total ionic charge must be greater than zero")
        result=100*(cat-ani)/(cat+ani)
    elif indicator_id=="shannon_diversity":
        counts=values.get("counts")
        if not isinstance(counts,list) or not counts or len(counts)>10000: raise ValueError("counts must be a non-empty list of at most 10000 values")
        nums=[_number({"v":x},"v") for x in counts]
        if any(x<0 for x in nums) or sum(nums)<=0: raise ValueError("counts must be non-negative with positive total")
        total=sum(nums); result=-sum((x/total)*__import__("math").log(x/total) for x in nums if x>0)
    else: raise ValueError("Unknown or not-yet-implemented indicator")
    if not isfinite(result): raise ValueError("calculation produced a non-finite result")
    return {"indicator_id":indicator_id,"value":result,"status":"calculated","source_values":values,"notice":"Mathematical result only; no source quality, threshold, ecological status or regulatory compliance is inferred."}
