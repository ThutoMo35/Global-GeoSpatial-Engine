"""Cross-domain environmental, geomagnetic and biohazard decision support.

Observational analytics only: this module does not diagnose disease, certify safe places,
predict earthquakes, or issue statutory public warnings.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timezone
from math import isfinite
from typing import Any
import httpx

NOAA_KP_URL = "https://services.swpc.noaa.gov/products/noaa-planetary-k-index.json"

SOURCE_CATALOGUE = {
    "geomagnetic": [
        {"id":"noaa_swpc_kp","name":"NOAA SWPC planetary K-index","url":NOAA_KP_URL,"status":"integrated_on_demand","scope":"Planetary geomagnetic activity index; not a local magnetic-field vector measurement."},
        {"id":"noaa_wmm2025","name":"NOAA/NCEI World Magnetic Model 2025","url":"https://www.ncei.noaa.gov/products/world-magnetic-model","status":"catalogued_model","scope":"Modelled main-field declination, inclination and intensity; valid 2025-2029."},
        {"id":"intermagnet","name":"INTERMAGNET geomagnetic observatories","url":"https://imag-data.bgs.ac.uk/GIN_V1/hapi","status":"integrated_on_demand","scope":"Ground observatory vector measurements via HAPI; station coverage, embargo and quality vary."},
        {"id":"noaa_swpc_space_weather","name":"NOAA Space Weather Prediction Center","url":"https://www.spaceweather.gov/data","status":"catalogued","scope":"Solar wind, geomagnetic storm watches/warnings and space-weather indices."},
        {"id":"nasa_donki","name":"NASA CCMC DONKI","url":"https://ccmc.gsfc.nasa.gov/tools/DONKI/","status":"catalogued","scope":"Coronal mass ejections, flares, shocks and linked space-weather events."}
    ],
    "biohazards": [
        {"id":"who_eios","name":"WHO Epidemic Intelligence from Open Sources","url":"https://www.who.int/initiatives/eios","status":"restricted_governed_access","scope":"Public-health event intelligence; not a general-purpose open scraping API."},
        {"id":"who_gho","name":"WHO Global Health Observatory","url":"https://www.who.int/data/gho","status":"catalogued","scope":"Validated aggregate health indicators; temporal and geographic resolution varies."},
        {"id":"who_gisrs","name":"WHO Global Influenza Surveillance and Response System","url":"https://www.who.int/initiatives/global-influenza-surveillance-and-response-system","status":"catalogued","scope":"Respiratory pathogen surveillance through authorised national networks."},
        {"id":"woah_wahis","name":"WOAH World Animal Health Information System","url":"https://wahis.woah.org/","status":"catalogued_public_portal","scope":"Officially reported animal disease events and zoonoses; report locations may be approximate."},
        {"id":"fao_empres_i","name":"FAO EMPRES-i","url":"https://data.apps.fao.org/static/sites/empres-i/about.html","status":"catalogued","scope":"Animal disease event intelligence from official and partner sources."},
        {"id":"cdc_wastewater","name":"CDC National Wastewater Surveillance System","url":"https://www.cdc.gov/nwss/","status":"catalogued_country_specific","scope":"Wastewater pathogen trends; US programme, not global coverage."}
    ],
    "environment": [
        {"id":"copernicus_ems","name":"Copernicus Emergency Management Service","url":"https://emergency.copernicus.eu/","status":"catalogued","scope":"Hazard monitoring, mapping, exposure and emergency-management products."},
        {"id":"glofas","name":"Global Flood Awareness System","url":"https://global-flood.emergency.copernicus.eu/","status":"catalogued","scope":"Global flood forecasts and monitoring products."},
        {"id":"open_meteo","name":"Open-Meteo","url":"https://open-meteo.com/","status":"existing_gge_integration","scope":"Weather and environmental forcing variables."}
    ]
}

ENVIRONMENTAL_FACTORS = [
    {"id":"hydrometeorology","factors":["rainfall_intensity","antecedent_rainfall","soil_moisture","river_stage","discharge","groundwater","temperature","humidity","wind","evapotranspiration"],"hazards":["flood","drought","landslide","heat","wildfire"]},
    {"id":"terrain_geology","factors":["slope","elevation","lithology","fault_distance","soil_type","drainage_density","karst","coastal_distance"],"hazards":["landslide","earthquake_impact","sinkhole","flood","erosion"]},
    {"id":"ecology_landcover","factors":["vegetation_health","fuel_load","land_cover_change","habitat_fragmentation","vector_habitat","surface_water_persistence"],"hazards":["wildfire","drought","vector_borne_disease","zoonosis"]},
    {"id":"air_water_soil_quality","factors":["PM2_5","PM10","ozone","NO2","SO2","water_turbidity","microbial_indicators","chemical_contaminants"],"hazards":["air_quality","waterborne_disease","toxic_exposure"]},
    {"id":"space_weather","factors":["planetary_Kp","Dst","solar_wind_speed","interplanetary_Bz","geomagnetic_field_intensity","field_declination","field_inclination"],"hazards":["space_weather","satellite_GNSS_radio_power_grid_disruption"]}
]

BIOHAZARD_DOMAINS = [
    {"id":"human_infectious","signals":["case_counts","test_positivity","hospital_admissions_aggregated","syndromic_indicators","laboratory_confirmations","wastewater_concentration"],"caveat":"Use aggregated, de-identified, authorised data; signals are not individual diagnoses."},
    {"id":"vector_borne","signals":["vector_abundance","vector_infection_rate","temperature_suitability","rainfall_lag","standing_water","land_cover"],"caveat":"Suitability indicates ecological conditions, not confirmed transmission."},
    {"id":"zoonotic","signals":["animal_morbidity","animal_mortality","laboratory_confirmation","wildlife_reports","livestock_movements_aggregated","human_animal_interface"],"caveat":"Distinguish official confirmed reports from unverified media or community signals."},
    {"id":"food_waterborne","signals":["water_microbiology","sanitation_indicators","food_chain_events","rainfall_flooding","temperature"],"caveat":"Laboratory and competent-authority confirmation required for outbreak classification."},
    {"id":"plant_agricultural","signals":["crop_symptoms","pest_trap_counts","pathogen_lab_results","weather_suitability","vegetation_indices"],"caveat":"Plant-health events must not be conflated with human or animal disease."}
]

ALERT_LEVELS = ["informational","watch","advisory","urgent_review","official_warning"]
PROHIBITED_AUTOMATIONS = [
    "No automated diagnosis or treatment advice.",
    "No public-health outbreak declaration from model output alone.",
    "No automatic evacuation, quarantine, movement restriction or emergency dispatch.",
    "No individual-level health profiling, re-identification or sensitive geolocation.",
    "No claim that a location is absolutely safe or risk-free.",
    "No geomagnetic anomaly-to-earthquake prediction inference."
]

def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()

def fetch_noaa_kp(timeout: float = 15.0) -> dict[str, Any]:
    """Fetch NOAA's public planetary K-index table with bounded timeout and response size."""
    with httpx.Client(timeout=timeout, follow_redirects=False) as client:
        response = client.get(NOAA_KP_URL, headers={"Accept":"application/json"})
        response.raise_for_status()
        if len(response.content) > 2_000_000:
            raise ValueError("NOAA response exceeded the 2 MB safety limit.")
        payload = response.json()
    if not isinstance(payload, list) or len(payload) < 2:
        raise ValueError("NOAA K-index response has an unexpected schema.")
    header = [str(x) for x in payload[0]]
    rows = []
    for raw in payload[1:]:
        if not isinstance(raw, list) or len(raw) != len(header):
            continue
        row = dict(zip(header, raw))
        try:
            kp = float(row.get("Kp") or row.get("kp"))
        except (TypeError, ValueError):
            continue
        if not isfinite(kp) or not 0 <= kp <= 9:
            continue
        rows.append({"observed_at":(str(row.get("time_tag") or row.get("time") or "") + ("+00:00" if str(row.get("time_tag") or row.get("time") or "") and not str(row.get("time_tag") or row.get("time") or "").endswith(("Z","+00:00")) else "")),
                     "kp":kp,"source":"NOAA SWPC planetary K-index"})
    return {"source":"NOAA SWPC","source_url":NOAA_KP_URL,"retrieved_at":utc_now(),
            "measurement_scope":"planetary_index_not_local_field_vector",
            "count":len(rows),"observations":rows}


INTERMAGNET_HAPI = "https://imag-data.bgs.ac.uk/GIN_V1/hapi"

def fetch_intermagnet_field(observatory: str, start: str, stop: str,
                            cadence: str = "PT1M", quality: str = "definitive") -> dict[str, Any]:
    """Fetch bounded ground-observatory vector observations via INTERMAGNET HAPI."""
    import csv
    import io
    code=observatory.strip().upper()
    if len(code)!=3 or not code.isalpha():
        raise ValueError("observatory must be a three-letter IAGA code.")
    if cadence not in {"PT1M","PT1S"}:
        raise ValueError("cadence must be PT1M or PT1S.")
    if quality not in {"definitive","quasi-def","adjusted","reported","best-avail"}:
        raise ValueError("Unsupported INTERMAGNET data quality selector.")
    def parse_time(value: str) -> datetime:
        dt=datetime.fromisoformat(value.replace("Z","+00:00"))
        if dt.tzinfo is None: raise ValueError("start and stop must include timezone.")
        return dt.astimezone(timezone.utc)
    begin,end=parse_time(start),parse_time(stop)
    if end<=begin: raise ValueError("stop must be later than start.")
    if (end-begin).total_seconds()>31*86400:
        raise ValueError("INTERMAGNET requests are limited to 31 days.")
    dataset=f"{code}/{quality}/{cadence}/xyzf"
    params={"dataset":dataset,"start":begin.isoformat().replace("+00:00","Z"),
            "stop":end.isoformat().replace("+00:00","Z"),"format":"csv"}
    with httpx.Client(timeout=25.0,follow_redirects=False) as client:
        response=client.get(INTERMAGNET_HAPI+"/data",params=params,headers={"Accept":"text/csv"})
        response.raise_for_status()
        if len(response.content)>5_000_000:
            raise ValueError("INTERMAGNET response exceeded the 5 MB safety limit.")
        body=response.text
    lines=[line for line in body.splitlines() if line.strip() and not line.lstrip().startswith("#")]
    if not lines: raise ValueError("INTERMAGNET returned no data rows.")
    table=list(csv.reader(io.StringIO("\\n".join(lines))))
    header=[x.strip().strip('"') for x in table[0]]
    names={name.lower():i for i,name in enumerate(header)}
    time_idx=names.get("time",0)
    component_aliases={"X":("x","north"),"Y":("y","east"),"Z":("z","vertical"),"F":("f","total")}
    indexes={}
    for component,aliases in component_aliases.items():
        for alias in aliases:
            if alias in names:
                indexes[component]=names[alias]; break
    if not {"X","Y","Z"}.issubset(indexes):
        raise ValueError("INTERMAGNET CSV schema did not expose X, Y and Z field components; no data ingested.")
    observations=[]
    for row in table[1:]:
        if len(row)<len(header): continue
        try:
            stamp=datetime.fromisoformat(row[time_idx].strip().replace("Z","+00:00"))
            if stamp.tzinfo is None: stamp=stamp.replace(tzinfo=timezone.utc)
        except (ValueError,IndexError): continue
        for component,index in indexes.items():
            try: value=float(row[index])
            except (ValueError,IndexError): continue
            if not isfinite(value): continue
            observations.append({"domain":"geomagnetic","source":"INTERMAGNET BGS HAPI",
                "observed_at":stamp.astimezone(timezone.utc).isoformat(),
                "metric":"geomagnetic_"+component.lower(),"value":value,"unit":"nT",
                "location_id":code,"quality_status":quality,"evidence_url":INTERMAGNET_HAPI})
            if len(observations)>50000:
                raise ValueError("INTERMAGNET request exceeded the 50,000 component-observation safety limit.")
    return {"provider":"INTERMAGNET BGS HAPI","dataset":dataset,"observatory":code,
            "retrieved_at":utc_now(),"record_count":len(observations),
            "components":sorted(indexes),"observations":observations,
            "measurement_scope":"ground_observatory_measured_field_components",
            "notice":"Observatory coverage, baseline correction, data quality and embargo vary. Check station metadata before scientific use."}

def validate_observation(record: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(record, dict):
        raise ValueError("Each observation must be an object.")
    domain = str(record.get("domain","")).strip().lower()
    if domain not in {"geomagnetic","environmental","biohazard"}:
        raise ValueError("domain must be geomagnetic, environmental or biohazard.")
    source = str(record.get("source","")).strip()
    if not source or len(source) > 300:
        raise ValueError("A bounded source identifier is required.")
    observed = record.get("observed_at")
    if not isinstance(observed,str):
        raise ValueError("observed_at must be timezone-aware ISO-8601.")
    try:
        dt = datetime.fromisoformat(observed.replace("Z","+00:00"))
    except ValueError as exc:
        raise ValueError("observed_at must be valid ISO-8601.") from exc
    if dt.tzinfo is None:
        raise ValueError("observed_at must include a timezone.")
    metric = str(record.get("metric","")).strip()
    if not metric or len(metric) > 120:
        raise ValueError("A bounded metric name is required.")
    value = record.get("value")
    if isinstance(value,bool) or not isinstance(value,(int,float)) or not isfinite(float(value)):
        raise ValueError("value must be a finite number.")
    clean = {"domain":domain,"source":source,"observed_at":dt.astimezone(timezone.utc).isoformat(),
             "metric":metric,"value":float(value),"unit":str(record.get("unit",""))[:40],
             "location_id":str(record.get("location_id",""))[:120],
             "quality_status":str(record.get("quality_status","unverified"))[:40],
             "evidence_url":str(record.get("evidence_url",""))[:1000]}
    return clean

def trend_analysis(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Robust descriptive trend and outlier screening, grouped by metric and location."""
    groups: dict[tuple[str,str], list[dict[str,Any]]] = defaultdict(list)
    for raw in records:
        item = validate_observation(raw)
        groups[(item["metric"],item["location_id"])].append(item)
    output=[]
    for (metric,location), items in groups.items():
        items.sort(key=lambda x:x["observed_at"])
        values=[x["value"] for x in items]
        n=len(values); mean=sum(values)/n
        med=sorted(values)[n//2] if n%2 else (sorted(values)[n//2-1]+sorted(values)[n//2])/2
        deviations=sorted(abs(v-med) for v in values)
        mad=deviations[n//2] if n%2 else (deviations[n//2-1]+deviations[n//2])/2
        flags=[]
        for item in items:
            score=(0.6745*(item["value"]-med)/mad) if mad>0 else 0.0
            if mad>0 and abs(score)>3.5:
                flags.append({"observed_at":item["observed_at"],"value":item["value"],"modified_z":round(score,3)})
        slope=None
        if n>=3:
            # OLS slope per observation index; not a time-normalised forecast.
            xm=(n-1)/2; ym=mean
            den=sum((i-xm)**2 for i in range(n))
            slope=sum((i-xm)*(v-ym) for i,v in enumerate(values))/den if den else 0.0
        output.append({"metric":metric,"location_id":location,"count":n,"mean":mean,"median":med,
                       "linear_slope_per_observation":slope,"outliers":flags,
                       "trend_status":"insufficient_data" if n<3 else ("increasing" if slope>0 else "decreasing" if slope<0 else "stable"),
                       "warning":"Descriptive trend only; not a forecast or causal finding."})
    return {"groups":output,"group_count":len(output)}

def combinatorial_signal_review(signals: list[dict[str, Any]]) -> dict[str, Any]:
    """Transparent co-occurrence counts; deliberately avoids causal/diagnostic inference."""
    counts=Counter()
    for signal in signals:
        if not isinstance(signal,dict): continue
        domain=str(signal.get("domain","unknown"))[:40]
        factor=str(signal.get("factor","unknown"))[:80]
        status=str(signal.get("status","observed"))[:40]
        counts[(domain,factor,status)]+=1
    return {"co_occurrence_counts":[{"domain":k[0],"factor":k[1],"status":k[2],"count":v}
            for k,v in sorted(counts.items())],
            "interpretation":"Co-occurrence is descriptive; it does not establish causality, transmission or a common source."}

def assess_relative_safety(factors: dict[str, Any]) -> dict[str, Any]:
    """Return a transparent screening score only when evidence coverage is adequate."""
    weights={"flood":0.22,"heat":0.18,"fire":0.14,"landslide":0.12,
             "air_quality":0.12,"biohazard":0.12,"industrial":0.10}
    scores={}; missing=[]
    for key,weight in weights.items():
        value=factors.get(key)
        if value is None:
            missing.append(key); continue
        if isinstance(value,bool) or not isinstance(value,(int,float)) or not 0<=float(value)<=1:
            raise ValueError(f"{key} risk must be a number from 0 to 1.")
        scores[key]=float(value)
    coverage=len(scores)/len(weights)
    if coverage<0.7:
        return {"status":"insufficient_evidence","coverage":coverage,"missing_factors":missing,
                "safe_zone_label":None,"recommendations":["Collect missing hazard, exposure and vulnerability layers."],
                "notice":"No safety classification is produced with inadequate evidence."}
    denom=sum(weights[k] for k in scores)
    composite=sum(weights[k]*scores[k] for k in scores)/denom
    band="lower_modelled_risk" if composite<0.25 else "moderate_modelled_risk" if composite<0.5 else "elevated_modelled_risk" if composite<0.75 else "high_modelled_risk"
    recommendations=[]
    if factors.get("flood",0)>=0.5: recommendations.append("Check authoritative flood maps, drainage, river levels and evacuation routes; avoid floodways.")
    if factors.get("heat",0)>=0.5: recommendations.append("Prioritise shade, drinking water, cooling access and heat-health plans.")
    if factors.get("fire",0)>=0.5: recommendations.append("Maintain defensible space, fuel breaks and verified emergency access.")
    if factors.get("landslide",0)>=0.5: recommendations.append("Obtain geotechnical review; avoid unstable slopes and drainage channels.")
    if factors.get("air_quality",0)>=0.5: recommendations.append("Check current official air-quality advisories and reduce exposure during episodes.")
    if factors.get("biohazard",0)>=0.5: recommendations.append("Consult public-health authorities; strengthen sanitation, vector control and verified surveillance.")
    if factors.get("industrial",0)>=0.5: recommendations.append("Review industrial hazard inventories, buffers and competent-authority emergency plans.")
    if not recommendations: recommendations.append("Continue monitoring and verify local official hazard and infrastructure information.")
    return {"status":"screening_only","coverage":coverage,"composite_relative_risk":round(composite,4),
            "safe_zone_label":band,"missing_factors":missing,"recommendations":recommendations,
            "notice":"Not a guarantee of safety, a land-use permit, evacuation instruction or substitute for local authority advice."}

def guardrail_assessment(alert: dict[str, Any]) -> dict[str, Any]:
    """Classify evidence readiness; only competent authorities can issue official warnings."""
    source_status=str(alert.get("source_status","unverified"))
    corroborations=int(alert.get("independent_sources",0) or 0)
    lab_confirmed=bool(alert.get("laboratory_confirmed",False))
    authority=bool(alert.get("competent_authority_reviewed",False))
    confidence=float(alert.get("confidence",0) or 0)
    if not 0<=confidence<=1: raise ValueError("confidence must be between 0 and 1.")
    if source_status!="verified" or corroborations<2 or confidence<0.8:
        level="informational"
    elif alert.get("domain")=="biohazard" and not lab_confirmed:
        level="watch"
    elif not authority:
        level="advisory"
    else:
        level="urgent_review"
    return {"recommended_internal_level":level,"official_warning_authorised":False,
            "requires_human_review":True,"requirements":{"verified_source":source_status=="verified",
            "independent_sources":corroborations,"laboratory_confirmation":lab_confirmed,
            "competent_authority_reviewed":authority},
            "notice":"GGE internal triage only. Official warnings must be issued by the legally competent authority."}

def catalogue() -> dict[str, Any]:
    return {"sources":SOURCE_CATALOGUE,"environmental_factors":ENVIRONMENTAL_FACTORS,
            "biohazard_domains":BIOHAZARD_DOMAINS,"alert_levels":ALERT_LEVELS,
            "prohibited_automations":PROHIBITED_AUTOMATIONS,
            "implementation_status":{"NOAA_Kp":"on-demand adapter implemented",
            "WMM2025":"model/source registered; local field computation not yet integrated",
            "INTERMAGNET":"registered; direct station adapter not yet integrated",
            "biohazard_surveillance":"source registry and guarded observation analytics; no restricted WHO feed access",
            "safe_zone":"relative screening only; requires validated local layers"}}
