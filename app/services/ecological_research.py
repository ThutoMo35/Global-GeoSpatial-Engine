"""Transparent ecological metrics and evidence-scored project feasibility screening."""
from __future__ import annotations
from math import log
from typing import Any

def biodiversity_indices(counts:list[float])->dict:
    if not counts or len(counts)>10000: raise ValueError("Provide 1..10000 species abundance counts")
    if any(isinstance(x,bool) or not isinstance(x,(int,float)) or x<0 or not float(x).is_integer() for x in counts):
        raise ValueError("Counts must be non-negative whole numbers")
    total=sum(counts); present=[x for x in counts if x>0]; richness=len(present)
    if total<=0: raise ValueError("Total abundance must be greater than zero")
    proportions=[x/total for x in present]
    shannon=-sum(p*log(p) for p in proportions)
    simpson=1-sum(p*p for p in proportions)
    pielou=shannon/log(richness) if richness>1 else 0.0
    return {"individuals":total,"species_richness":richness,"shannon_H":shannon,
      "simpson_1_minus_D":simpson,"pielou_evenness":pielou,
      "limitations":["Indices depend on sampling design, detectability, taxonomic resolution and sampling effort.",
       "Do not compare surveys without checking method, season, effort and coverage."]}

def ecological_process_catalogue():
    return {"domains":[
      {"id":"biodiversity","methods":["species richness","Shannon and Simpson diversity","evenness","occupancy study design","species distribution modelling (data required)"]},
      {"id":"habitats","methods":["habitat classification","patch area and edge metrics","fragmentation and connectivity assessment","riparian and wetland condition"]},
      {"id":"ecosystem_function","methods":["primary productivity proxies","vegetation phenology","carbon stock accounting (validated allometry required)","nutrient cycling study design"]},
      {"id":"population_ecology","methods":["abundance and density estimation","mark-recapture study design","occupancy and detection modelling","population viability analysis (demographic data required)","predator-prey dynamics: classical Lotka-Volterra and logistic prey with Holling type II response (simulation; calibration data required)","spatial patch population scenarios with habitat suitability, geodesic dispersal, environmental stress and Monte Carlo uncertainty (scenario model; validation required)"]},
      {"id":"landscape_ecology","methods":["land-cover change","corridor and barrier analysis","landscape connectivity","human-wildlife interface screening"]},
      {"id":"threats_and_restoration","methods":["invasive species monitoring","fire regime analysis","grazing pressure assessment","restoration prioritisation","ecosystem service assessment"]}],
      "data_needs":["georeferenced surveys","sampling effort and detection metadata","taxonomy and confidence","season/date","habitat and land cover","patch-level rainfall and temperature with units, period and source","normalized vegetation-support score with derivation and source","disease and invasive-pressure observations with detection metadata","threat and management records","species-specific abundance time series, survey effort, observation uncertainty and documented interaction evidence for model calibration"],
      "limitations":["Catalogue and selected indices are implemented; advanced ecological models need validated data, specialist methods and independent evaluation.",
       "Predator-prey simulations are deterministic scenarios, not population forecasts unless fitted and independently validated against suitable field observations."]}

def feasibility_assessment(criteria:list[dict[str,Any]],context:dict[str,Any]|None=None)->dict:
    if not criteria or len(criteria)>30: raise ValueError("Provide 1..30 feasibility criteria")
    total_weight=0.0; weighted=0.0; missing=[]; details=[]
    seen=set()
    for item in criteria:
        if not isinstance(item,dict): raise ValueError("Each criterion must be an object")
        name=str(item.get("name","")).strip()
        if not name or name in seen: raise ValueError("Criterion names must be non-empty and unique")
        seen.add(name)
        weight=item.get("weight"); score=item.get("score")
        if isinstance(weight,bool) or not isinstance(weight,(int,float)) or weight<=0: raise ValueError("Weights must be positive numbers")
        if score is not None and (isinstance(score,bool) or not isinstance(score,(int,float)) or not 1<=score<=5): raise ValueError("Scores must be 1..5 or null")
        evidence=str(item.get("evidence","")).strip()
        if score is None or not evidence: missing.append(name)
        else: total_weight+=float(weight); weighted+=float(weight)*float(score)
        details.append({"name":name,"weight":weight,"score":score,"evidence_supplied":bool(evidence),"status":"scored" if score is not None and evidence else "evidence_gap"})
    coverage=sum(1 for x in details if x["status"]=="scored")/len(details)
    score_pct=(weighted/total_weight/5*100) if total_weight else None
    if coverage<0.6 or score_pct is None: decision="insufficient_evidence"
    elif score_pct>=75: decision="promising_subject_to_due_diligence"
    elif score_pct>=55: decision="conditional_or_pilot"
    else: decision="not_currently_favourable"
    return {"decision":decision,"weighted_score_percent":score_pct,"evidence_coverage":coverage,
      "criteria":details,"evidence_gaps":missing,"context":context or {},
      "method":"transparent_weighted_screen_v1","warning":"This is a preliminary decision-support screen, not a bankable feasibility study, EIA approval, legal opinion or engineering certification. Weights and scores are user-supplied; run sensitivity analysis and independent specialist review."}
