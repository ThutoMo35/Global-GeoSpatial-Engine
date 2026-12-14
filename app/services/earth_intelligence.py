"""SDG, meteorology, geology, hydrology, environmental aspects and pattern analytics."""
from __future__ import annotations
from datetime import datetime, timezone
from typing import Any
import math
import httpx

SDG_BASE = "https://unstats.un.org/SDGAPI/v1/sdg"
MACROSTRAT_BASE = "https://macrostrat.org/api/v2"
USGS_WATER_BASE = "https://api.waterdata.usgs.gov"
OPEN_METEO_BASE = "https://api.open-meteo.com/v1"

ASPECTS = [
 {"id":"air","name":"Air quality and atmospheric environment","receptors":["people","vegetation","wildlife","materials","climate"],"pressures":["combustion","industry","dust","wildfire","odour","greenhouse gases"],"indicators":["PM2.5","PM10","NO2","SO2","O3","CO","VOCs","odour","GHG emissions"]},
 {"id":"climate_meteorology","name":"Climate, meteorology and climate change","receptors":["communities","infrastructure","ecosystems","water security"],"pressures":["heat","drought","extreme rainfall","wind","lightning","climate change"],"indicators":["temperature","precipitation","SPI","SPEI","heat days","extreme rainfall","wind","GHG inventory","climate vulnerability"]},
 {"id":"geology_geohazards","name":"Geology, geomorphology and geohazards","receptors":["landforms","soil","infrastructure","groundwater","people"],"pressures":["excavation","blasting","subsidence","slope instability","seismicity"],"indicators":["lithology","faults","geological structures","slope","landform change","subsidence","seismic hazard"]},
 {"id":"soils_land","name":"Soils, land capability and land use","receptors":["soil","agriculture","habitats","settlements"],"pressures":["erosion","contamination","compaction","salinisation","land conversion"],"indicators":["soil loss","soil organic carbon","pH","EC","land cover","soil depth","land capability"]},
 {"id":"surface_water","name":"Surface water, hydrology and drainage","receptors":["rivers","dams","wetlands","people","ecosystems"],"pressures":["abstraction","effluent","runoff","sedimentation","flow alteration"],"indicators":["streamflow","water level","flood extent","catchment condition","sediment load","water balance"]},
 {"id":"groundwater","name":"Groundwater and hydrogeology","receptors":["aquifers","boreholes","springs","dependent ecosystems","users"],"pressures":["abstraction","contamination","recharge change","mining"],"indicators":["water level","yield","recharge","drawdown","aquifer properties","groundwater quality"]},
 {"id":"water_quality","name":"Water quality and aquatic environment","receptors":["surface water","groundwater","wetlands","people","aquatic biota"],"pressures":["effluent","agricultural runoff","mine drainage","salinity","pathogens"],"indicators":["pH","EC","TDS","DO","BOD","COD","turbidity","nutrients","metals","microbiology"]},
 {"id":"biodiversity","name":"Biodiversity, habitats and ecosystem services","receptors":["species","habitats","connectivity","ecosystem services"],"pressures":["fragmentation","invasive species","harvesting","pollution","fire"],"indicators":["species richness","occupancy","habitat extent","connectivity","threat status","ecosystem condition"]},
 {"id":"vegetation_forestry","name":"Vegetation, forestry and rangelands","receptors":["woodlands","grasslands","rangelands","forests"],"pressures":["overgrazing","fire","harvesting","drought","invasive plants"],"indicators":["NDVI","vegetation cover","biomass","woody cover","rangeland condition","fire scars"]},
 {"id":"wildlife","name":"Wildlife and fauna","receptors":["mammals","birds","reptiles","invertebrates","aquatic fauna"],"pressures":["habitat loss","barriers","poaching","human-wildlife conflict","disease"],"indicators":["abundance","distribution","movement","mortality","corridor integrity","conflict incidents"]},
 {"id":"wetlands","name":"Wetlands and aquatic ecosystems","receptors":["wetland habitat","waterbirds","fisheries","floodplains"],"pressures":["drainage","abstraction","pollution","fire","invasive species"],"indicators":["wetland extent","hydroperiod","vegetation condition","waterbird counts","connectivity"]},
 {"id":"noise_vibration","name":"Noise, vibration and blasting","receptors":["communities","workers","wildlife","structures"],"pressures":["traffic","industrial plant","construction","blasting"],"indicators":["LAeq","Lmax","vibration PPV","blast overpressure"]},
 {"id":"light_visual","name":"Light, visual and landscape character","receptors":["residents","tourism landscapes","wildlife","heritage"],"pressures":["night lighting","structures","mining","roads"],"indicators":["night radiance","viewshed","visual magnitude","landscape sensitivity"]},
 {"id":"waste_chemicals","name":"Waste, hazardous substances and contaminated land","receptors":["soil","water","air","people","biota"],"pressures":["solid waste","hazardous waste","chemicals","tailings","spills"],"indicators":["waste generation","recovery rate","contaminant concentration","leachate","spill frequency"]},
 {"id":"social_economic","name":"Socio-economic conditions and livelihoods","receptors":["households","workers","businesses","vulnerable groups"],"pressures":["resettlement","land access change","employment change","economic displacement"],"indicators":["employment","income","livelihood security","local procurement","service access","distributional equity"]},
 {"id":"community_health","name":"Community health, safety and wellbeing","receptors":["residents","children","workers","vulnerable groups"],"pressures":["pollution exposure","traffic","disease vectors","noise","hazards"],"indicators":["exposure","incidence","injury","access to health services","community safety"]},
 {"id":"occupational_health","name":"Occupational health and safety","receptors":["employees","contractors","visitors"],"pressures":["physical","chemical","biological","ergonomic","psychosocial hazards"],"indicators":["exposure levels","incidents","near misses","lost-time injury","occupational disease"]},
 {"id":"traffic_transport","name":"Traffic, transport and access","receptors":["road users","communities","wildlife","infrastructure"],"pressures":["construction traffic","haulage","road access","vehicle-wildlife interaction"],"indicators":["traffic volume","road safety","dust","roadkill","access disruption"]},
 {"id":"cultural_heritage","name":"Cultural, archaeological and palaeontological heritage","receptors":["sites","landscape","intangible heritage","communities"],"pressures":["development","erosion","vandalism","climate hazards"],"indicators":["site condition","disturbance","chance finds","buffer integrity","community heritage values"]},
 {"id":"land_tenure_displacement","name":"Land tenure, access, resettlement and displacement","receptors":["landholders","customary users","communities"],"pressures":["land acquisition","access restrictions","economic displacement"],"indicators":["affected households","land access","compensation status","livelihood restoration"]},
 {"id":"resources_energy","name":"Resource use, energy and circularity","receptors":["natural capital","communities","ecosystems"],"pressures":["water/energy demand","raw material use","inefficient processes"],"indicators":["energy intensity","water intensity","material footprint","reuse","recycling"]},
 {"id":"disaster_risk","name":"Disaster risk, resilience and emergency management","receptors":["people","assets","ecosystems","critical services"],"pressures":["flood","drought","fire","heatwave","storm","industrial accident"],"indicators":["hazard","exposure","vulnerability","risk","response time","recovery"]},
 {"id":"cumulative_transboundary","name":"Cumulative, induced and transboundary effects","receptors":["shared catchments","regional airsheds","migratory species","border communities"],"pressures":["multiple projects","upstream activities","regional emissions","induced development"],"indicators":["cumulative footprint","shared water balance","regional pollutant load","cross-border impacts"]},
 {"id":"governance","name":"Governance, human rights and environmental justice","receptors":["communities","traditional institutions","rights holders"],"pressures":["exclusion","unequal benefit distribution","inadequate consultation"],"indicators":["participation","grievances","benefit distribution","access to information","procedural fairness"]},
]""SDG, meteorology, geology, hydrology, environmental aspects and pattern analytics."""
from __future__ import annotations
from datetime import datetime, timezone
from typing import Any
import math
import httpx

SDG_BASE = "https://unstats.un.org/SDGAPI/v1/sdg"
MACROSTRAT_BASE = "https://macrostrat.org/api/v2"
USGS_WATER_BASE = "https://api.waterdata.usgs.gov"
OPEN_METEO_BASE = "https://api.open-meteo.com/v1"

ASPECTS = [
 {"id":"air","name":"Air quality","receptors":["human health","vegetation","materials","climate"],"pressures":["combustion","industry","dust","wildfire"],"indicators":["PM2.5","PM10","NO2","SO2","O3","CO"]},
 {"id":"water","name":"Water resources and quality","receptors":["surface water","groundwater","wetlands","people","ecosystems"],"pressures":["abstraction","effluent","runoff","sedimentation"],"indicators":["flow","level","pH","EC","turbidity","nutrients","metals","microbiology"]},
 {"id":"land_soil","name":"Land and soil","receptors":["soil","land capability","agriculture","habitats"],"pressures":["erosion","contamination","compaction","salinisation","land conversion"],"indicators":["soil loss","soil organic carbon","pH","EC","land cover","vegetation condition"]},
 {"id":"biodiversity","name":"Biodiversity and ecosystem services","receptors":["species","habitats","connectivity","ecosystem services"],"pressures":["fragmentation","invasive species","harvesting","pollution","fire"],"indicators":["species richness","occupancy","habitat extent","connectivity"]},
 {"id":"climate","name":"Climate and hazards","receptors":["communities","infrastructure","ecosystems","water security"],"pressures":["heat","drought","extreme rainfall","wind","fire weather"],"indicators":["temperature","precipitation","SPI","SPEI","heat days","extreme rainfall"]},
 {"id":"noise_light","name":"Noise and artificial light","receptors":["people","wildlife"],"pressures":["transport","industry","urban lighting"],"indicators":["LAeq","night-time radiance"]},
 {"id":"waste_chemicals","name":"Waste and hazardous substances","receptors":["soil","water","air","people","biota"],"pressures":["solid waste","hazardous waste","chemicals","tailings"],"indicators":["waste generation","recovery rate","contaminant concentration","leachate"]},
 {"id":"heritage","name":"Cultural and archaeological heritage","receptors":["sites","landscape","intangible heritage"],"pressures":["development","erosion","vandalism","climate hazards"],"indicators":["site condition","disturbance","buffer integrity"]},
]

LAW_REGISTER = [
 {"id":"BW_ENV_ASSESSMENT","jurisdiction":"Botswana","title":"Environmental Assessment Act, Chapter 65:07","topic":["EIA","screening","scoping","mitigation","monitoring"],"source":"https://elaws.gov.bw/principal-legislation/environmental-assessment/","status":"official_portal_reference","note":"Check consolidated amendments, subsidiary instruments and commencement."},
 {"id":"BW_WASTE","jurisdiction":"Botswana","title":"Waste Management Act, Chapter 65:06","topic":["waste","hazardous waste","pollution"],"source":"https://elaws.gov.bw/","status":"official_portal_catalogue","note":"Search Botswana e-Laws for current consolidated text and regulations."},
 {"id":"BW_ATMOSPHERIC","jurisdiction":"Botswana","title":"Atmospheric Pollution (Prevention) Act, Chapter 65:03","topic":["air emissions","industrial pollution"],"source":"https://elaws.gov.bw/","status":"official_portal_catalogue","note":"Verify current text, regulations and applicability."},
 {"id":"BW_WATER","jurisdiction":"Botswana","title":"Water Act, Chapter 34:01","topic":["water abstraction","water pollution","water resources"],"source":"https://elaws.gov.bw/","status":"official_portal_catalogue","note":"Verify current consolidated text, permits and subsidiary legislation."},
 {"id":"BW_MET","jurisdiction":"Botswana","title":"National Meteorological Service Act, 2009","topic":["meteorological services","weather data"],"source":"https://elaws.gov.bw/","status":"official_portal_catalogue","note":"Data access terms and authority responsibilities require confirmation."},
 {"id":"INTL_ESPOO","jurisdiction":"International","title":"Convention on Environmental Impact Assessment in a Transboundary Context (Espoo)","topic":["transboundary EIA"],"source":"https://unece.org/environment-policy/environmental-assessment/espoo-convention"},
 {"id":"INTL_AARHUS","jurisdiction":"International","title":"Convention on Access to Information, Public Participation in Decision-making and Access to Justice in Environmental Matters (Aarhus)","topic":["environmental information","public participation","access to justice"],"source":"https://unece.org/environment-policy/public-participation/aarhus-convention"},
 {"id":"INTL_BIODIVERSITY","jurisdiction":"International","title":"Convention on Biological Diversity","topic":["biodiversity","conservation","impact assessment"],"source":"https://www.cbd.int/convention/"},
 {"id":"INTL_UNFCCC","jurisdiction":"International","title":"United Nations Framework Convention on Climate Change and Paris Agreement","topic":["climate","GHG","adaptation","mitigation"],"source":"https://unfccc.int/"},
 {"id":"INTL_RAM","jurisdiction":"International","title":"Ramsar Convention on Wetlands","topic":["wetlands","waterbirds","wetland conservation"],"source":"https://www.ramsar.org/"},
 {"id":"INTL_BASEL","jurisdiction":"International","title":"Basel Convention on the Control of Transboundary Movements of Hazardous Wastes and Their Disposal","topic":["hazardous waste","transboundary movement"],"source":"https://www.basel.int/"},
 {"id":"INTL_STOCKHOLM","jurisdiction":"International","title":"Stockholm Convention on Persistent Organic Pollutants","topic":["persistent organic pollutants","chemicals"],"source":"https://www.pops.int/"},
 {"id":"INTL_UNCCD","jurisdiction":"International","title":"United Nations Convention to Combat Desertification","topic":["desertification","drought","land degradation"],"source":"https://www.unccd.int/"},
 {"id":"INTL_CITES","jurisdiction":"International","title":"Convention on International Trade in Endangered Species of Wild Fauna and Flora","topic":["wildlife trade","species"],"source":"https://cites.org/"},
]

PROVIDERS = [
 {"id":"unsd_sdg","domain":"sustainable_development","status":"live_adapter","url":"https://unstats.un.org/sdgapi/swagger/","coverage":"Global SDG indicator observations; country coverage varies","licence":"UNSD data attribution and release metadata; check series source"},
 {"id":"open_meteo","domain":"meteorology","status":"live_adapter","url":"https://open-meteo.com/en/docs","coverage":"Global model-based forecasts and historical weather; variable/model dependent","licence":"Terms differ between free non-commercial and commercial services"},
 {"id":"copernicus_cds_era5","domain":"meteorology_climate","status":"catalogue_only_credentials_and_dataset_terms","url":"https://cds.climate.copernicus.eu/en/how-to-api","coverage":"Global reanalysis; dataset-dependent","licence":"Accept dataset-specific terms before retrieval"},
 {"id":"chirps_v3","domain":"precipitation","status":"catalogue_only_gridded_download","url":"https://www.chc.ucsb.edu/data/chirps3","coverage":"60N-60S; 1981-present; gridded precipitation"},
 {"id":"macrostrat_v2","domain":"geology","status":"live_adapter","url":"https://macrostrat.org/api","coverage":"Integrated map units and stratigraphic records; mapped coverage varies","licence":"CC BY 4.0; attribute Macrostrat and original sources"},
 {"id":"usgs_water","domain":"hydrology","status":"live_adapter_us_only","url":"https://api.waterdata.usgs.gov/","coverage":"United States monitoring network only"},
 {"id":"hydrosheds","domain":"hydrography","status":"catalogue_only_download","url":"https://www.hydrosheds.org/products","coverage":"Global hydrography products; resolution varies"},
]

def catalogue() -> dict:
 return {"providers":PROVIDERS,"environmental_aspects":ASPECTS,"legislation":LAW_REGISTER,
         "retrieved_at":datetime.now(timezone.utc).isoformat(),
         "legal_notice":"Research index only, not legal advice. Applicability, ratification, commencement, amendments, permits and regulations must be checked with official authorities."}

async def sdg_goals() -> dict:
 async with httpx.AsyncClient(timeout=25) as c:
  r=await c.get(f"{SDG_BASE}/Goal/List",params={"includechildren":"true"})
  r.raise_for_status()
 return {"provider":"UNSD SDG API","goals":r.json(),"retrieved_at":datetime.now(timezone.utc).isoformat()}

async def sdg_observations(indicator: str, area_code: int=72, start_year: int|None=None, end_year: int|None=None, page_size:int=100) -> dict:
 if not indicator or len(indicator)>80 or not indicator.replace("_","").replace(".","").isalnum(): raise ValueError("Invalid SDG indicator code.")
 if not 1<=page_size<=500: raise ValueError("page_size must be 1..500.")
 params={"indicator":indicator,"areaCode":area_code,"page":1,"pageSize":page_size}
 if start_year is not None: params["timePeriodStart"]=start_year
 if end_year is not None: params["timePeriodEnd"]=end_year
 if start_year is not None and end_year is not None and start_year>end_year: raise ValueError("start_year must be <= end_year.")
 async with httpx.AsyncClient(timeout=25) as c:
  r=await c.get(f"{SDG_BASE}/Indicator/Data",params=params); r.raise_for_status()
 return {"provider":"UNSD SDG API","query":params,"data":r.json(),"retrieved_at":datetime.now(timezone.utc).isoformat()}

async def weather(latitude:float, longitude:float, days:int=7) -> dict:
 if not -90<=latitude<=90 or not -180<=longitude<=180: raise ValueError("Invalid WGS84 coordinates.")
 if not 1<=days<=16: raise ValueError("forecast days must be 1..16.")
 params={"latitude":latitude,"longitude":longitude,"forecast_days":days,
         "daily":"temperature_2m_max,temperature_2m_min,precipitation_sum,wind_speed_10m_max",
         "hourly":"temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m"}
 async with httpx.AsyncClient(timeout=25) as c:
  r=await c.get(f"{OPEN_METEO_BASE}/forecast",params=params); r.raise_for_status()
 return {"provider":"Open-Meteo","data":r.json(),"retrieved_at":datetime.now(timezone.utc).isoformat(),
         "note":"Numerical weather model output; not a substitute for official meteorological warnings."}

async def geology(latitude:float, longitude:float) -> dict:
 if not -90<=latitude<=90 or not -180<=longitude<=180: raise ValueError("Invalid WGS84 coordinates.")
 async with httpx.AsyncClient(timeout=25,headers={"User-Agent":"GGE/0.5.1 (geospatial research)"}) as c:
  r=await c.get(f"{MACROSTRAT_BASE}/geologic_units/map",params={"lat":latitude,"lng":longitude})
  r.raise_for_status()
 return {"provider":"Macrostrat API v2","latitude":latitude,"longitude":longitude,
         "data":r.json(),"licence":"CC BY 4.0; cite Macrostrat and original map sources.",
         "retrieved_at":datetime.now(timezone.utc).isoformat(),
         "note":"Regional map interpretation only; not a substitute for site investigation, borehole logs or geological survey."}

async def usgs_water(station_id:str, parameter_code:str|None=None) -> dict:
 if not station_id or len(station_id)>40: raise ValueError("A valid USGS monitoring location identifier is required.")
 params={"monitoring_location_id":station_id,"time_series_data":["continuous"]}
 if parameter_code: params["parameter_code"]=parameter_code
 async with httpx.AsyncClient(timeout=25) as c:
  r=await c.get(f"{USGS_WATER_BASE}/ogcapi/v0/collections/continuous/items",params=params)
  r.raise_for_status()
 return {"provider":"USGS Water Data API","geographic_scope":"United States only","query":params,
         "data":r.json(),"retrieved_at":datetime.now(timezone.utc).isoformat(),
         "note":"USGS station coverage does not extend to Botswana; use local agencies and global gridded products there."}

def detect_patterns(values:list[float], window:int=5, z_threshold:float=2.5, cusum_drift:float=0.5) -> dict:
 if len(values)<8 or len(values)>100000: raise ValueError("Provide 8..100000 ordered numeric observations.")
 if any(not isinstance(v,(int,float)) or not math.isfinite(v) for v in values): raise ValueError("All values must be finite numbers.")
 if not 3<=window<=min(1000,len(values)//2): raise ValueError("window must be 3..half the series length (max 1000).")
 if z_threshold<=0 or cusum_drift<0: raise ValueError("Thresholds must be positive/non-negative.")
 mean=sum(values)/len(values); variance=sum((v-mean)**2 for v in values)/len(values); sd=math.sqrt(variance)
 z=[(v-mean)/sd if sd else 0.0 for v in values]
 anomalies=[i for i,v in enumerate(z) if abs(v)>=z_threshold]
 rolling=[]
 for i in range(window-1,len(values)):
  chunk=values[i-window+1:i+1]; rolling.append({"index":i,"mean":sum(chunk)/window})
 # Two-sided cumulative sum over standardised residuals.
 pos=neg=0.0; shifts=[]
 for i,resid in enumerate(z):
  pos=max(0.0,pos+resid-cusum_drift); neg=min(0.0,neg+resid+cusum_drift)
  if pos>=5 or neg<=-5: shifts.append(i); pos=neg=0.0
 return {"algorithm":"descriptive_timeseries_pattern_suite_v1","n":len(values),
         "summary":{"mean":mean,"standard_deviation":sd,"minimum":min(values),"maximum":max(values)},
         "anomaly_indices":anomalies,"anomaly_z_scores":[z[i] for i in anomalies],
         "rolling_mean":rolling,"cusum_change_signal_indices":shifts,
         "limitations":"Indices refer to input order; provide evenly spaced observations for temporal interpretation. Signals are exploratory, not causal or automatically confirmed change points.",
         "observations_modified":False}

def cluster_spatial_points(points:list[dict],epsilon_km:float=10.0,min_samples:int=3)->dict:
 """Bounded DBSCAN-like clustering for WGS84 point observations using haversine distance."""
 if not 1<=len(points)<=5000: raise ValueError("Provide 1..5000 spatial points.")
 if not 0<epsilon_km<=500 or not 1<=min_samples<=len(points): raise ValueError("Invalid epsilon_km or min_samples.")
 coords=[]
 for i,p in enumerate(points):
  lat=p.get("latitude"); lon=p.get("longitude")
  if not isinstance(lat,(int,float)) or not isinstance(lon,(int,float)) or not -90<=lat<=90 or not -180<=lon<=180:
   raise ValueError(f"Point {i} must contain valid WGS84 latitude and longitude.")
  coords.append((float(lat),float(lon)))
 def distance(a,b):
  rad=math.pi/180
  dlat=(b[0]-a[0])*rad; dlon=(b[1]-a[1])*rad
  h=math.sin(dlat/2)**2+math.cos(a[0]*rad)*math.cos(b[0]*rad)*math.sin(dlon/2)**2
  return 6371.0088*2*math.asin(min(1,math.sqrt(h)))
 neighbours=[[j for j,q in enumerate(coords) if distance(p,q)<=epsilon_km] for p in coords]
 labels=[None]*len(points); cluster=0
 for i in range(len(points)):
  if labels[i] is not None: continue
  if len(neighbours[i])<min_samples:
   labels[i]=-1; continue
  labels[i]=cluster; queue=list(neighbours[i]); seen=set(queue)
  while queue:
   j=queue.pop(0)
   if labels[j]==-1: labels[j]=cluster
   if labels[j] is not None: continue
   labels[j]=cluster
   if len(neighbours[j])>=min_samples:
    for k in neighbours[j]:
     if k not in seen: seen.add(k); queue.append(k)
  cluster+=1
 groups=[]
 for cid in range(cluster):
  members=[i for i,label in enumerate(labels) if label==cid]
  groups.append({"cluster":cid,"point_indices":members,"count":len(members),
                 "centroid":{"latitude":sum(coords[i][0] for i in members)/len(members),
                             "longitude":sum(coords[i][1] for i in members)/len(members)}})
 return {"algorithm":"haversine_dbscan_v1","clusters":groups,
         "noise_indices":[i for i,label in enumerate(labels) if label==-1],
         "epsilon_km":epsilon_km,"min_samples":min_samples,
         "limitations":"Density clusters depend on selected scale and sampling effort; not proof of a causal hotspot.",
         "observations_modified":False}
