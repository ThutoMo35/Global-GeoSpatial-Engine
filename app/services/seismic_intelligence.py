"""Seismic ingestion, transparent catalogue statistics and multi-hazard model registry.

This module provides observations and empirical/probabilistic estimates, not deterministic
earthquake predictions or public warning issuance.
"""
from __future__ import annotations

import math
from datetime import datetime, timezone
from typing import Any

import httpx

USGS_EVENT_API = "https://earthquake.usgs.gov/fdsnws/event/1/query"

SEISMIC_CONCEPTS = [
    {"id":"plate_tectonics","name":"Plate tectonics and active fault systems","class":"physical_framework","role":"Source geometry and tectonic setting"},
    {"id":"elastic_rebound","name":"Elastic rebound theory","class":"physical_theory","role":"Fault strain accumulation and release"},
    {"id":"gutenberg_richter","name":"Gutenberg–Richter frequency-magnitude relation","class":"empirical_law","role":"Magnitude-frequency distribution; estimate b-value"},
    {"id":"aki_maximum_likelihood","name":"Aki maximum-likelihood b-value estimator","class":"statistical_estimator","role":"Estimate b-value above a completeness threshold"},
    {"id":"omori_utsu","name":"Omori–Utsu aftershock decay","class":"empirical_model","role":"Aftershock rate decay following a mainshock"},
    {"id":"etas","name":"Epidemic-Type Aftershock Sequence (ETAS)","class":"point_process_model","role":"Triggered and background seismicity forecasting; requires calibrated catalogue"},
    {"id":"poisson_recurrence","name":"Poisson recurrence model","class":"probabilistic_model","role":"Time-independent event occurrence probabilities"},
    {"id":"renewal_bpt","name":"Renewal / Brownian Passage Time model","class":"probabilistic_model","role":"Time-dependent recurrence on sufficiently characterised faults"},
    {"id":"psha","name":"Probabilistic Seismic Hazard Analysis (PSHA)","class":"hazard_framework","role":"Integrate source, recurrence, ground motion and uncertainty"},
    {"id":"dsha","name":"Deterministic Seismic Hazard Analysis (DSHA)","class":"scenario_framework","role":"Defined credible earthquake scenarios; not a forecast"},
    {"id":"gmpe","name":"Ground-Motion Prediction Equations (GMPEs)","class":"empirical_model_family","role":"Estimate shaking conditional on magnitude, distance, mechanism and site"},
    {"id":"wave_propagation","name":"Seismic wave propagation","class":"physical_theory","role":"P, S and surface-wave travel and attenuation"},
    {"id":"site_response","name":"Local site response / Vs30","class":"geophysical_model","role":"Soil and near-surface amplification"},
    {"id":"coulomb_stress","name":"Coulomb stress transfer","class":"physical_model","role":"Assess stress changes on receiver faults; not deterministic prediction"},
    {"id":"liquefaction","name":"Liquefaction triggering and susceptibility","class":"geotechnical_model","role":"Ground-failure susceptibility under shaking"},
    {"id":"landslide_triggering","name":"Seismically triggered slope failure","class":"multi_hazard_model","role":"Slope stability and shaking-triggered landslide susceptibility"},
    {"id":"tsunami_generation","name":"Earthquake-tsunami generation","class":"multi_hazard_model","role":"Seafloor displacement, propagation and inundation"},
    {"id":"fragility_vulnerability","name":"Fragility and vulnerability functions","class":"impact_model","role":"Damage probability conditional on intensity and asset class"},
    {"id":"exposure_risk","name":"Hazard × exposure × vulnerability","class":"risk_framework","role":"Consequences, losses and affected population"},
    {"id":"bayesian_inference","name":"Bayesian inference and model updating","class":"statistical_framework","role":"Update estimates as evidence and priors change"},
    {"id":"ensemble_forecasting","name":"Ensemble and logic-tree modelling","class":"uncertainty_framework","role":"Represent model and parameter uncertainty"},
    {"id":"extreme_value_theory","name":"Extreme Value Theory (GEV / GPD-POT)","class":"statistical_framework","role":"Tail behaviour and return-level analysis where assumptions hold"},
    {"id":"spatiotemporal_point_process","name":"Spatiotemporal point-process analysis","class":"statistical_framework","role":"Clustering, triggering and event-rate variation"},
]

NATURAL_HAZARD_MODELS = [
    {"id":"earthquake","name":"Earthquake","models":["PSHA","DSHA","Gutenberg–Richter","Omori–Utsu","ETAS","Poisson recurrence","renewal/BPT","GMPE","Coulomb stress transfer"],"metrics":["magnitude","depth_km","seismic_moment_nm","radiated_energy_j","b_value","p_value","aftershock_rate","PGA","PGV","SA","MMI","exceedance_probability","return_period","liquefaction_susceptibility","fatalities_estimate","economic_loss"]},
    {"id":"tsunami","name":"Tsunami","models":["seafloor displacement","shallow-water wave equations","numerical propagation/inundation","probabilistic tsunami hazard analysis"],"metrics":["wave_height_m","arrival_time_min","flow_depth_m","inundation_extent_km2","runup_m","exposed_population"]},
    {"id":"volcano","name":"Volcanic unrest/eruption","models":["volcanic seismicity","deformation time-series","gas flux trends","Bayesian event trees","eruption source parameter models"],"metrics":["earthquake_rate","RSAM","SSAM","SO2_flux","CO2/SO2","deformation_mm","ash_load","VEI_scenario","exposure"]},
    {"id":"flood","name":"Riverine/pluvial/coastal flood","models":["rainfall-runoff","unit hydrograph","SCS-CN","HEC-HMS/HEC-RAS","Saint-Venant equations","Manning flow","GEV/GPD-POT","hydrodynamic inundation"],"metrics":["rainfall_mm","SPI","soil_moisture","discharge_m3s","water_level_m","flow_velocity_ms","flood_depth_m","inundation_km2","return_period","exposed_population"]},
    {"id":"drought","name":"Meteorological/agricultural/hydrological drought","models":["SPI","SPEI","PDSI","soil-water balance","run theory","copula-based compound drought"],"metrics":["SPI_1_3_6_12","SPEI","PDSI","soil_moisture_percentile","rainfall_anomaly_percent","streamflow_percentile","vegetation_health","drought_duration","severity","affected_area"]},
    {"id":"tropical_cyclone","name":"Tropical cyclone","models":["numerical weather prediction","ensemble track/intensity forecast","statistical-dynamical guidance","wind-field parametric models","storm surge hydrodynamics"],"metrics":["track_error_km","intensity_error_ms","maximum_sustained_wind_ms","minimum_pressure_hpa","wind_radii_km","rainfall_mm","storm_surge_m","landfall_probability","exposure"]},
    {"id":"severe_storm","name":"Severe convective storm/lightning/hail","models":["NWP ensembles","radar extrapolation/nowcasting","convective available potential energy","storm cell tracking"],"metrics":["CAPE_Jkg","wind_gust_ms","hail_diameter_mm","lightning_density","rainfall_rate_mmhr","probability_of_exceedance"]},
    {"id":"wildfire","name":"Wildfire","models":["Fire Weather Index (FWI)","Canadian FWI system","Rothermel rate-of-spread","fire behaviour models","satellite hotspot/change detection"],"metrics":["FFMC","DMC","DC","ISI","BUI","FWI","rate_of_spread","fireline_intensity","burned_area_ha","fuel_moisture","exposure"]},
    {"id":"landslide","name":"Landslide/debris flow","models":["infinite-slope factor of safety","TRIGRS","SHALSTAB","SINMAP","rainfall thresholds","susceptibility ensembles"],"metrics":["slope_deg","factor_of_safety","rainfall_intensity_duration","soil_saturation","displacement_mm","susceptibility","runout_distance_m","exposed_population"]},
    {"id":"heatwave","name":"Heatwave/extreme temperature","models":["ETCCDI percentile indices","heat-health early warning","wet-bulb temperature","urban heat balance"],"metrics":["TXx","TNx","WSDI","CSDI","heat_index","wet_bulb_c","UTCI","excess_heat_factor","excess_mortality_estimate"]},
    {"id":"cold_wave","name":"Cold wave/frost","models":["temperature anomaly","wind chill","frost probability models"],"metrics":["minimum_temperature_c","wind_chill_c","frost_days","duration_days","exposure"]},
    {"id":"coastal_erosion","name":"Coastal erosion/storm surge","models":["shoreline change rates","Bruun-rule screening","wave-runup models","hydrodynamic coastal inundation"],"metrics":["shoreline_change_myr","significant_wave_height_m","runup_m","surge_m","erosion_rate","assets_at_risk"]},
    {"id":"avalanche","name":"Snow avalanche","models":["snowpack stability","snow-cover energy balance","avalanche terrain models"],"metrics":["new_snow_cm","snow_water_equivalent_mm","slope_deg","stability_index","release_probability","runout_zone"]},
    {"id":"sinkhole","name":"Sinkhole/ground collapse","models":["karst susceptibility","groundwater drawdown and subsidence models","InSAR deformation monitoring"],"metrics":["subsidence_mm_yr","groundwater_level_m","cavity_susceptibility","deformation_rate"]},
    {"id":"dust_storm","name":"Dust storm / sandstorm","models":["wind erosion threshold","dust emission schemes","aerosol transport and dispersion"],"metrics":["wind_speed_ms","soil_erodibility","vegetation_cover_percent","PM10","dust_optical_depth","visibility_km"]},
    {"id":"glacial_lake_outburst","name":"Glacial lake outburst flood","models":["lake-volume estimation","dam-breach hydraulics","hydrodynamic flood routing"],"metrics":["lake_volume_m3","dam_freeboard_m","breach_discharge_m3s","arrival_time_min","inundation_depth_m"]},
    {"id":"compound_cascading","name":"Compound and cascading hazards","models":["multi-hazard event trees","Bayesian networks","system dynamics","copula dependence models","cascading infrastructure failure"],"metrics":["joint_probability","conditional_probability","dependency_strength","cascading_failure_probability","multi_hazard_exposure","compound_return_period"]},
]

def concept_catalogue() -> dict[str, Any]:
    return {
        "seismic_theories_and_models": SEISMIC_CONCEPTS,
        "natural_hazard_models": NATURAL_HAZARD_MODELS,
        "forecast_verification_metrics": [
            "Brier score", "Brier skill score", "logarithmic score", "CRPS",
            "reliability/calibration curve", "sharpness", "ROC-AUC", "precision",
            "recall/probability of detection", "false alarm ratio", "critical success index",
            "F1 score", "balanced accuracy", "MAE", "RMSE", "mean bias",
            "NSE", "KGE", "POD", "FAR", "CSI", "lead time", "spatial overlap/IoU",
            "prediction interval coverage", "ensemble spread-skill ratio",
        ],
        "cross_cutting_prediction_frameworks": [
            "Bayesian inference", "frequentist estimation", "state-space/Kalman filtering",
            "ARIMA/SARIMA", "generalized additive models", "random forests",
            "gradient boosting", "spatiotemporal deep learning", "physics-informed models",
            "ensemble forecasts", "Monte Carlo uncertainty propagation",
            "Extreme Value Theory", "change-point detection", "anomaly detection",
            "survival/reliability analysis", "causal inference (when design permits)",
            "data assimilation", "downscaling", "nowcasting",
        ],
        "guardrail": "This is a curated model registry, not a claim that every model is implemented or valid for every hazard. Each model requires domain-appropriate data, calibration, validation and uncertainty reporting.",
    }


def normalize_usgs_feature(feature: dict[str, Any]) -> dict[str, Any]:
    props = feature.get("properties") or {}
    geom = feature.get("geometry") or {}
    coords = geom.get("coordinates") or []
    if len(coords) < 3:
        raise ValueError("USGS event geometry must include longitude, latitude and depth")
    lon, lat, depth = (float(coords[0]), float(coords[1]), float(coords[2]))
    mag = props.get("mag")
    stamp = props.get("time")
    event_id = feature.get("id") or props.get("code")
    if not event_id or stamp is None:
        raise ValueError("Event identifier and timestamp are required")
    if not (-180 <= lon <= 180 and -90 <= lat <= 90 and depth >= 0):
        raise ValueError("Event coordinates or depth are outside valid ranges")
    if mag is not None and not (-2 <= float(mag) <= 10):
        raise ValueError("Magnitude is outside the supported validation range")
    observed = datetime.fromtimestamp(float(stamp) / 1000, tz=timezone.utc).isoformat()
    return {
        "id": str(event_id), "observed_at": observed, "longitude": lon, "latitude": lat,
        "depth_km": depth, "magnitude": float(mag) if mag is not None else None,
        "magnitude_type": props.get("magType"), "place": props.get("place"),
        "status": props.get("status"), "event_type": props.get("type"),
        "updated_at_ms": props.get("updated"), "source_url": feature.get("properties", {}).get("url"),
        "source": "USGS ComCat FDSN Event API",
    }


def fetch_usgs_events(params: dict[str, Any], timeout: float = 25.0) -> dict[str, Any]:
    allowed = {"starttime","endtime","minmagnitude","maxmagnitude","latitude","longitude",
               "maxradiuskm","minlatitude","maxlatitude","minlongitude","maxlongitude",
               "orderby","limit","eventtype"}
    query = {k: v for k, v in params.items() if k in allowed and v is not None}
    if "starttime" not in query or "endtime" not in query:
        raise ValueError("Explicit starttime and endtime are required")
    if "limit" not in query:
        query["limit"] = 2000
    query["limit"] = min(2000, max(1, int(query["limit"])))
    try:
        start = datetime.fromisoformat(str(query["starttime"]).replace("Z", "+00:00"))
        end = datetime.fromisoformat(str(query["endtime"]).replace("Z", "+00:00"))
        if start.tzinfo is None:
            start = start.replace(tzinfo=timezone.utc)
        if end.tzinfo is None:
            end = end.replace(tzinfo=timezone.utc)
        if start >= end:
            raise ValueError("starttime must be earlier than endtime")
    except (TypeError, ValueError) as exc:
        raise ValueError("starttime and endtime must be valid ISO-8601 values in chronological order") from exc
    if query.get("minmagnitude") is not None and query.get("maxmagnitude") is not None:
        if float(query["minmagnitude"]) > float(query["maxmagnitude"]):
            raise ValueError("minmagnitude must not exceed maxmagnitude")
    query.setdefault("eventtype", "earthquake")
    query["format"] = "geojson"
    if ("latitude" in query or "longitude" in query or "maxradiuskm" in query) and not all(
        key in query for key in ("latitude","longitude","maxradiuskm")
    ):
        raise ValueError("Circle searches require latitude, longitude and maxradiuskm together")
    if any(key in query for key in ("minlatitude","maxlatitude","minlongitude","maxlongitude")) and not all(
        key in query for key in ("minlatitude","maxlatitude","minlongitude","maxlongitude")
    ):
        raise ValueError("Rectangle searches require all four bounds")
    response = httpx.get(USGS_EVENT_API, params=query, timeout=timeout,
                         headers={"User-Agent":"GlobalGeoSpatialEngine/0.7 seismic-data-client"})
    response.raise_for_status()
    payload = response.json()
    if payload.get("type") != "FeatureCollection":
        raise ValueError("USGS response was not a GeoJSON FeatureCollection")
    events = [normalize_usgs_feature(item) for item in payload.get("features", [])]
    return {
        "provider":"USGS ComCat", "provider_url":str(response.url),
        "retrieved_at":datetime.now(timezone.utc).isoformat(),
        "catalogue_metadata":payload.get("metadata",{}), "events":events,
        "count":len(events), "query":query,
    }


def _valid_magnitudes(events: list[dict[str, Any]]) -> list[float]:
    return sorted(float(e["magnitude"]) for e in events if e.get("magnitude") is not None)


def seismic_statistics(events: list[dict[str, Any]], completeness_magnitude: float = 2.5,
                       observation_years: float | None = None) -> dict[str, Any]:
    if not 0 <= completeness_magnitude <= 10:
        raise ValueError("completeness_magnitude must be between 0 and 10")
    mags = _valid_magnitudes(events)
    magnitude_types = sorted({str(e.get("magnitude_type")).lower() for e in events if e.get("magnitude_type")})
    typed_magnitude_count = sum(1 for e in events if e.get("magnitude") is not None and e.get("magnitude_type"))
    complete = [m for m in mags if m >= completeness_magnitude]
    result: dict[str, Any] = {
        "event_count":len(events), "magnitude_count":len(mags),
        "magnitude_types":magnitude_types, "typed_magnitude_count":typed_magnitude_count,
        "completeness_magnitude":completeness_magnitude,
        "complete_event_count":len(complete),
        "magnitude_min":min(mags) if mags else None,
        "magnitude_max":max(mags) if mags else None,
        "mean_magnitude":sum(mags)/len(mags) if mags else None,
        "b_value":None, "b_value_status":"insufficient_complete_events",
        "poisson_probability_next_year":None,
    }
    if typed_magnitude_count != len(mags):
        result["b_value_status"] = "missing_magnitude_scale_metadata"
    elif len(magnitude_types) > 1:
        result["b_value_status"] = "mixed_magnitude_scales_require_homogenisation"
    elif len(complete) >= 20:
        mean_mag = sum(complete)/len(complete)
        delta = 0.1
        denominator = mean_mag - (completeness_magnitude - delta/2)
        if denominator > 0:
            b = math.log10(math.e) / denominator
            result["b_value"] = b
            result["b_value_status"] = "exploratory_aki_maximum_likelihood_homogeneous_scale"
    if observation_years is not None:
        if observation_years <= 0:
            raise ValueError("observation_years must be positive")
        if typed_magnitude_count == len(mags) and len(magnitude_types) == 1:
            rate = len(complete)/observation_years
            result["annual_rate_above_completeness"] = rate
            result["poisson_probability_next_year"] = 1 - math.exp(-rate)
            result["poisson_model_warning"] = "Stationary catalogue-rate baseline only; not a fault-based PSHA or short-term earthquake prediction."
        else:
            result["poisson_model_warning"] = "Rate estimate withheld because magnitude-scale metadata are missing or mixed."
    mw_values = [float(e["magnitude"]) for e in events
                 if e.get("magnitude") is not None
                 and str(e.get("magnitude_type") or "").lower() in {"mw","mww","mwc","mwr","mwb","mwp"}]
    moments = [10 ** (1.5*m + 9.1) for m in mw_values]
    energies = [10 ** (1.5*m + 4.8) for m in mw_values]
    result["moment_energy_mw_event_count"] = len(mw_values)
    result["seismic_moment_nm_sum"] = sum(moments) if moments else None
    result["radiated_energy_j_sum_approx"] = sum(energies) if energies else None
    result["energy_note"] = "Moment and radiated-energy approximations are calculated only for recognised Mw-type magnitudes; other magnitude scales require a documented conversion."
    return result


def analyse_aftershock_decay(events: list[dict[str, Any]], mainshock_time: str) -> dict[str, Any]:
    try:
        origin = datetime.fromisoformat(mainshock_time.replace("Z","+00:00"))
        if origin.tzinfo is None:
            raise ValueError
    except (AttributeError, TypeError, ValueError) as exc:
        raise ValueError("mainshock_time must be timezone-aware ISO-8601") from exc
    days = []
    for event in events:
        raw = event.get("observed_at")
        if not raw:
            continue
        try:
            stamp = datetime.fromisoformat(raw.replace("Z","+00:00"))
            if stamp.tzinfo is None:
                continue
            elapsed = (stamp-origin).total_seconds()/86400
            if elapsed > 0:
                days.append(elapsed)
        except (TypeError, ValueError):
            continue
    if len(days) < 10:
        return {"model":"Omori-Utsu","status":"insufficient_aftershock_observations",
                "n":len(days),"p":None,"c_days":None,"warning":"Requires a defined mainshock, complete sequence and declustering/completeness review."}
    # Grid-search a simple Poisson-bin likelihood proxy; parameters are exploratory.
    best = None
    edges = [0.25,0.5,1,2,4,7,14,30,60,90]
    counts = [sum(1 for d in days if edges[i] <= d < edges[i+1]) for i in range(len(edges)-1)]
    widths = [edges[i+1]-edges[i] for i in range(len(edges)-1)]
    for p in [0.6+i*0.05 for i in range(29)]:
        for c in [0.01,0.03,0.1,0.3,1.0,2.0]:
            rates = [((edges[i+1]+c)**(1-p)-(edges[i]+c)**(1-p))/(1-p)
                     if abs(p-1)>1e-8 else math.log((edges[i+1]+c)/(edges[i]+c))
                     for i in range(len(widths))]
            scale = sum(counts)/max(sum(rates),1e-12)
            loss = sum((counts[i]-scale*rates[i])**2/(counts[i]+1) for i in range(len(counts)))
            if best is None or loss < best[0]:
                best = (loss,p,c,scale)
    return {"model":"Omori-Utsu","status":"exploratory_fit","n":len(days),
            "p":best[1],"c_days":best[2],"productivity_scale":best[3],
            "fit_score_weighted_deviance_proxy":best[0],
            "warning":"Exploratory binned fit only, not a validated operational aftershock forecast. Sequence completeness, spatial window, declustering and out-of-sample calibration are required."}


def seismic_analysis(events: list[dict[str, Any]], completeness_magnitude: float = 2.5,
                     observation_years: float | None = None) -> dict[str, Any]:
    if not isinstance(events,list) or len(events)>10000:
        raise ValueError("events must be a list with at most 10000 entries")
    summary = seismic_statistics(events,completeness_magnitude,observation_years)
    return {
        "status":"descriptive_and_exploratory",
        "summary":summary,
        "event_timeline":[{k:e.get(k) for k in ("id","observed_at","longitude","latitude","depth_km","magnitude","magnitude_type","place")} for e in events[-500:]],
        "aftershock_analysis_available":True,
        "outputs":["catalogue_summary","event_timeline","magnitude_frequency_summary","b_value_if_sample_sufficient","poisson_baseline_if_exposure_supplied","aftershock_decay_if_mainshock_defined"],
        "limitations":["No exact earthquake prediction.","No ground-motion map without a validated GMPE, source model, site conditions and required inputs.",
                       "No public early-warning capability; this service consumes catalogued events, which may arrive after shaking.",
                       "No hazard or impact result is certified for engineering or emergency operations."],
    }


def forecast_verification(probabilities: list[float], observations: list[int],
                          decision_threshold: float = 0.5) -> dict[str, Any]:
    """Verify binary probabilistic hazard forecasts against observed outcomes."""
    if not probabilities or len(probabilities) != len(observations):
        raise ValueError("probabilities and observations must have equal non-zero lengths")
    if len(probabilities) > 100000:
        raise ValueError("At most 100000 forecast-observation pairs are supported")
    if not 0 < decision_threshold < 1:
        raise ValueError("decision_threshold must be between 0 and 1")
    if any(not 0 <= float(p) <= 1 for p in probabilities):
        raise ValueError("All forecast probabilities must be between 0 and 1")
    if any(int(y) not in (0, 1) or y != int(y) for y in observations):
        raise ValueError("Observations must be binary 0/1 values")
    n = len(probabilities)
    p = [float(x) for x in probabilities]
    y = [int(x) for x in observations]
    brier = sum((p[i]-y[i])**2 for i in range(n))/n
    eps = 1e-15
    log_score = -sum(y[i]*math.log(max(eps,p[i]))+(1-y[i])*math.log(max(eps,1-p[i])) for i in range(n))/n
    predicted = [int(x >= decision_threshold) for x in p]
    tp = sum(a == 1 and b == 1 for a,b in zip(predicted,y,strict=True))
    tn = sum(a == 0 and b == 0 for a,b in zip(predicted,y,strict=True))
    fp = sum(a == 1 and b == 0 for a,b in zip(predicted,y,strict=True))
    fn = sum(a == 0 and b == 1 for a,b in zip(predicted,y,strict=True))
    precision = tp/(tp+fp) if tp+fp else None
    recall = tp/(tp+fn) if tp+fn else None
    far = fp/(tp+fp) if tp+fp else None
    csi = tp/(tp+fp+fn) if tp+fp+fn else None
    f1 = 2*precision*recall/(precision+recall) if precision is not None and recall is not None and precision+recall else None
    bins = []
    for lower in [i/10 for i in range(10)]:
        members = [i for i,x in enumerate(p) if lower <= x < lower+0.1 or (lower == 0.9 and x == 1)]
        if members:
            bins.append({"lower":lower,"upper":round(lower+0.1,1),"count":len(members),
                         "mean_forecast_probability":sum(p[i] for i in members)/len(members),
                         "observed_frequency":sum(y[i] for i in members)/len(members)})
    climatology = sum(y)/n
    reference = sum((climatology-v)**2 for v in y)/n
    return {
        "sample_count":n,"event_prevalence":climatology,"brier_score":brier,
        "brier_skill_score":1-brier/reference if reference > 0 else None,
        "mean_log_loss":log_score,"decision_threshold":decision_threshold,
        "confusion_matrix":{"true_positive":tp,"true_negative":tn,"false_positive":fp,"false_negative":fn},
        "precision":precision,"probability_of_detection_recall":recall,
        "false_alarm_ratio":far,"critical_success_index":csi,"f1_score":f1,
        "calibration_bins":bins,
        "limitations":["Scores evaluate supplied forecasts only; they do not validate the forecast-generation model.",
                       "Use time-ordered out-of-sample evaluation and account for class imbalance, spatial dependence and event rarity.",
                       "A Brier skill score is undefined when the climatological reference score is zero."],
    }


def validate_seismic_event_record(record: dict[str, Any]) -> dict[str, Any]:
    """Validate a canonical event before it enters the shared observation ledger."""
    if not isinstance(record, dict):
        raise ValueError("Each seismic event must be an object")
    required = ("id","observed_at","longitude","latitude","depth_km")
    missing = [key for key in required if record.get(key) is None]
    if missing:
        raise ValueError("Seismic event missing required fields: " + ", ".join(missing))
    try:
        stamp = datetime.fromisoformat(str(record["observed_at"]).replace("Z","+00:00"))
        if stamp.tzinfo is None:
            raise ValueError
        lon, lat, depth = float(record["longitude"]), float(record["latitude"]), float(record["depth_km"])
    except (TypeError, ValueError) as exc:
        raise ValueError("Event time must be timezone-aware ISO-8601 and coordinates/depth numeric") from exc
    if not (-180 <= lon <= 180 and -90 <= lat <= 90 and depth >= 0):
        raise ValueError("Event longitude, latitude or depth is outside valid ranges")
    magnitude = record.get("magnitude")
    if magnitude is not None:
        try:
            magnitude = float(magnitude)
        except (TypeError, ValueError) as exc:
            raise ValueError("Event magnitude must be numeric") from exc
        if not -2 <= magnitude <= 10:
            raise ValueError("Event magnitude is outside the supported validation range")
        if not record.get("magnitude_type"):
            raise ValueError("Magnitude scale/type is required when magnitude is supplied")
    clean = dict(record)
    clean.update({
        "id":str(record["id"]),
        "observed_at":stamp.astimezone(timezone.utc).isoformat(),
        "longitude":lon,"latitude":lat,"depth_km":depth,
        "magnitude":magnitude,
    })
    return clean
