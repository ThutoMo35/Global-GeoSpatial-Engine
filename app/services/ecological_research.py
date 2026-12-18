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
      {"id":"population_ecology","methods":["abundance and density estimation","mark-recapture study design","occupancy and detection modelling","population viability analysis (demographic data required)"]},
      {"id":"landscape_ecology","methods":["land-cover change","corridor and barrier analysis","landscape connectivity","human-wildlife interface screening"]},
      {"id":"threats_and_restoration","methods":["invasive species monitoring","fire regime analysis","grazing pressure assessment","restoration prioritisation","ecosystem service assessment"]}],
      "data_needs":["georeferenced surveys","sampling effort and detection metadata","taxonomy and confidence","season/date","habitat and land cover","threat and management records"],
      "limitations":["Catalogue and selected indices are implemented; advanced ecological models need validated data, specialist methods and independent evaluation."]}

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


# Ecological principles, theories, hypotheses and mathematical models.
# Classification is deliberate: not every ecological idea is a theorem or law.
ECOLOGICAL_CONCEPTS = [
 {"id":"LIEBIG_MINIMUM","name":"Liebig's law of the minimum","kind":"limiting-factor principle","status":"reference_only","concept":"Growth or production can be constrained by the essential resource in shortest supply relative to requirement.","use":"Diagnose limiting nutrients, water or light; avoid assuming one limiting factor when co-limitation or interactions occur.","caveat":"Resource availability, stoichiometry and biological demand vary across organisms and conditions."},
 {"id":"SHELFORD_TOLERANCE","name":"Shelford's law of tolerance","kind":"ecological principle","status":"reference_only","concept":"Organisms have minimum, optimum and maximum tolerance limits for environmental conditions.","use":"Interpret species distributions against temperature, salinity, pH, moisture or pollution gradients.","caveat":"Tolerance depends on life stage, acclimation, interactions and multiple simultaneous stressors."},
 {"id":"COMPETITIVE_EXCLUSION","name":"Competitive exclusion principle","kind":"principle","status":"reference_only","concept":"Species competing for the same limiting resource under stable conditions cannot indefinitely occupy an identical niche.","use":"Frame competition and niche differentiation studies.","caveat":"Disturbance, spatial heterogeneity, resource partitioning and non-equilibrium dynamics can permit coexistence."},
 {"id":"NICHE","name":"Ecological niche theory","kind":"theory","status":"reference_only","concept":"Species persistence and performance depend on multidimensional environmental conditions and interactions.","use":"Species distribution, habitat suitability and niche overlap.","caveat":"Modelled suitability is not proof of occupancy; sampling bias and dispersal constraints matter."},
 {"id":"ISLAND_BIOGEOGRAPHY","name":"Theory of island biogeography","kind":"theory","status":"reference_only","concept":"Island species richness reflects a dynamic balance of immigration and extinction, influenced by area and isolation.","use":"Protected-area design, habitat fragments and reserve networks.","caveat":"Mainland habitat patches are not literal islands; matrix quality and history affect transfer."},
 {"id":"METAPOPULATION","name":"Metapopulation theory","kind":"theory","status":"reference_only","concept":"Regional populations persist through local extinctions and recolonisation among habitat patches.","use":"Corridors, patch networks, recolonisation and extinction risk.","caveat":"Requires patch occupancy, dispersal and local extinction/recolonisation evidence."},
 {"id":"SPECIES_AREA","name":"Species-area relationship","kind":"empirical ecological relationship","status":"reference_only","equation":"S = c A^z","use":"Compare species richness with habitat area and fragmentation.","caveat":"c and z are context-specific; sampling effort and habitat quality must be controlled."},
 {"id":"LOGISTIC_GROWTH","name":"Logistic population growth","kind":"mathematical model","status":"executable","equation":"dN/dt = r N (1 - N/K)","use":"Illustrate density-dependent growth toward carrying capacity.","caveat":"Assumes constant r and K in the basic form; real populations fluctuate and have age structure and delays."},
 {"id":"EXPONENTIAL_GROWTH","name":"Exponential population growth","kind":"mathematical model","status":"executable","equation":"dN/dt = r N","use":"Short-term unconstrained growth approximation.","caveat":"Not a credible long-term model when resources, disease, predation or space limit growth."},
 {"id":"LOTKA_VOLTERRA","name":"Lotka-Volterra predator-prey model","kind":"mathematical model","status":"derivative_executable","equation":"dN/dt = alpha N - beta N P; dP/dt = delta beta N P - gamma P","use":"Explore idealised predator-prey interaction dynamics.","caveat":"Basic model omits refuges, functional responses, carrying capacity, age structure and environmental stochasticity."},
 {"id":"TROPHIC_CASCADE","name":"Trophic cascade hypothesis","kind":"hypothesis/framework","status":"reference_only","concept":"Changes at one trophic level can propagate through food-web interactions to other levels.","use":"Test predator, herbivore, vegetation and ecosystem response linkages.","caveat":"Food webs are context-dependent; omnivory, subsidies and compensatory responses may weaken cascades."},
 {"id":"ENERGY_FLOW","name":"Ecological energy transfer / trophic efficiency","kind":"ecological principle","status":"reference_only","concept":"Energy transfer between trophic levels is inefficient and energy is dissipated through metabolism and heat.","use":"Food-web and ecosystem energy-budget reasoning.","caveat":"The often-quoted 10% is a rough heuristic, not a universal constant or theorem."},
 {"id":"SUCCESSION","name":"Ecological succession","kind":"theory/framework","status":"reference_only","concept":"Community composition and ecosystem structure change through time after disturbance or on newly available substrate.","use":"Restoration trajectories and post-fire or post-mining recovery.","caveat":"Succession is not always linear, deterministic or toward one stable climax community."},
 {"id":"INTERMEDIATE_DISTURBANCE","name":"Intermediate disturbance hypothesis","kind":"hypothesis","status":"reference_only","concept":"In some systems, intermediate disturbance can maintain high diversity by limiting competitive exclusion while allowing colonisation.","use":"Evaluate fire, grazing, flood and disturbance-diversity relationships.","caveat":"Empirical support is context-dependent; do not assume a universal hump-shaped response."},
 {"id":"RESILIENCE","name":"Ecological resilience and regime shifts","kind":"theory/framework","status":"reference_only","concept":"Ecosystems may absorb disturbance yet retain key structures/functions, or cross thresholds into alternative states.","use":"Drought, eutrophication, rangeland degradation and recovery assessment.","caveat":"Thresholds and early-warning signals are difficult to estimate and may be confounded by trends and noise."},
 {"id":"SOURCE_SINK","name":"Source-sink dynamics","kind":"population ecology framework","status":"reference_only","concept":"High-quality source habitats produce surplus individuals while sink habitats require immigration to persist.","use":"Landscape conservation and habitat network analysis.","caveat":"Requires demographic rates and movement data, not occurrence records alone."},
 {"id":"ECOLOGICAL_STOICHIOMETRY","name":"Ecological stoichiometry","kind":"framework","status":"reference_only","concept":"Elemental ratios and nutrient constraints influence organisms, trophic interactions and ecosystem processes.","use":"C:N:P measurements, nutrient limitation and aquatic productivity.","caveat":"Elemental ratios alone do not establish limitation or causal response."},
 {"id":"MASS_BALANCE","name":"Conservation of mass / ecosystem budgets","kind":"physical conservation law","status":"reference_only","equation":"change in storage = inputs - outputs + internal sources - internal sinks","use":"Catchment water, nutrient, carbon and contaminant budgets.","caveat":"Control volume, period, units and unmeasured fluxes must be explicit."},
 {"id":"ENERGY_CONSERVATION","name":"Conservation of energy","kind":"physical law","status":"reference_only","concept":"Energy is conserved while transformed; ecosystem energy budgets track incoming, stored and dissipated energy.","use":"Energy balance, radiation and ecosystem metabolism.","caveat":"Define system boundary and distinguish energy flux from biomass or carbon stock."},
 {"id":"DIVERSITY_STABILITY","name":"Biodiversity-stability hypotheses","kind":"hypothesis family","status":"reference_only","concept":"Diversity may influence productivity stability, resistance and recovery through response diversity and functional complementarity.","use":"Assess functional diversity and temporal ecosystem stability.","caveat":"Stability has multiple definitions; richness alone is insufficient."},
 {"id":"LANDSCAPE_CONNECTIVITY","name":"Landscape connectivity theory","kind":"framework","status":"reference_only","concept":"Movement and ecological flows depend on structural and functional connectivity across a landscape.","use":"Corridor design, fragmentation, wildlife movement and gene flow.","caveat":"Structural proximity is not equivalent to demonstrated functional movement."}
]

def ecological_theory_catalogue() -> dict:
    return {"concepts":ECOLOGICAL_CONCEPTS,"classification_note":"Distinguishes physical laws, ecological principles, theories, hypotheses, empirical relationships and mathematical models. A concept is not a universally proven theorem merely because it is widely taught.","implementation_note":"Only logistic and exponential growth and the instantaneous Lotka-Volterra derivatives are executable here; other concepts are reference frameworks pending data and validated model implementation."}

def apply_ecological_model(model_id: str, values: dict[str, Any]) -> dict:
    from math import isfinite
    if not isinstance(values,dict): raise ValueError("values must be an object")
    def num(key):
        x=values.get(key)
        if isinstance(x,bool) or not isinstance(x,(int,float)) or not isfinite(float(x)):
            raise ValueError(f"{key} must be a finite number")
        return float(x)
    if model_id in {"LOGISTIC_GROWTH","EXPONENTIAL_GROWTH"}:
        n,r=num("population"),num("intrinsic_growth_rate")
        if n<0: raise ValueError("population must be non-negative")
        if model_id=="LOGISTIC_GROWTH":
            k=num("carrying_capacity")
            if k<=0: raise ValueError("carrying_capacity must be positive")
            rate=r*n*(1-n/k)
            equation="dN/dt = r*N*(1-N/K)"
        else:
            rate=r*n
            equation="dN/dt = r*N"
        return {"model_id":model_id,"instantaneous_population_rate":rate,"unit":"individuals per supplied time unit","equation":equation,"status":"calculated","notice":"Instantaneous derivative only, not a forecast or integrated trajectory."}
    if model_id=="LOTKA_VOLTERRA":
        n,p=num("prey"),num("predator")
        alpha,beta,delta,gamma=(num(k) for k in ("prey_growth_rate","predation_rate","predator_conversion_efficiency","predator_mortality_rate"))
        if min(n,p,alpha,beta,delta,gamma)<0: raise ValueError("populations and parameters must be non-negative")
        return {"model_id":model_id,"prey_rate":alpha*n-beta*n*p,"predator_rate":delta*beta*n*p-gamma*p,"unit":"population units per supplied time unit","status":"calculated","notice":"Instantaneous derivatives for the idealised basic model; not a calibrated ecological forecast."}
    raise ValueError("Unknown or not-yet-executable ecological model")
