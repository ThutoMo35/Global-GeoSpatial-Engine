"""Research discovery, evidence probing, scrutiny and critique.

This module performs deterministic metadata/claim checks. It does not assert
that a cited paper is true, that a URL is reachable, or that a result is causal.
"""
from __future__ import annotations
import re
from typing import Any
from app.services.data_providers import provider_catalogue

DOI_RE=re.compile(r"^10\.\d{4,9}/[-._;()/:A-Z0-9]+$",re.I)
URL_RE=re.compile(r"^https?://",re.I)

def _text(value: Any) -> str:
    return value.strip() if isinstance(value,str) else ""

def discover(query: str="", domain: str|None=None, source_type: str|None=None) -> dict:
    """Search existing GGE environmental data and research-provider registries."""
    q=_text(query).lower()
    allowed_domains={"climate","land","soil","water","hydrology","ecology","biodiversity","atmosphere","marine","geology","remote_sensing","environment"}
    if domain and domain.lower() not in allowed_domains:
        raise ValueError("Unsupported domain filter")
    if source_type and source_type not in {"raster","vector","api","research_provider","map","all"}:
        raise ValueError("source_type must be raster, vector, api, research_provider, map or all")
    from pathlib import Path
    import json
    root=Path(__file__).resolve().parents[2]
    records=[]
    for filename in ("environmental_datasets.json","environmental_indicators.json","research_sources.json"):
        path=root/"catalog"/filename
        if not path.is_file(): continue
        try: data=json.loads(path.read_text(encoding="utf-8"))
        except (OSError,json.JSONDecodeError): continue
        for item in data.get("datasets",data.get("indicators",data.get("providers",[]))):
            hay=" ".join(str(item.get(k,"")) for k in ("id","provider","name","theme","themes","domain","domains","kind","format","coverage","access","url")).lower()
            if q and q not in hay: continue
            themes=item.get("theme",item.get("domain",""))
            if isinstance(themes,list): themes=" ".join(themes)
            if domain and domain.lower() not in (str(themes)+" "+str(item.get("domain",""))).lower(): continue
            fmt=" ".join(item.get("format",[])) if isinstance(item.get("format"),list) else str(item.get("format",""))\n            if filename=="research_sources.json":\n                if source_type and source_type not in {"all","research_provider","api"}: continue\n                records.append({"record_type":"research_source","source_type":"research_provider",**item})\n                continue
            inferred="raster" if any(x in fmt.lower() for x in ("geotiff","cog","netcdf","hdf","grib","zarr")) else "vector" if any(x in fmt.lower() for x in ("shapefile","geopackage","geojson","pbf","vector")) else "api" if "api" in fmt.lower() or "api" in str(item.get("access","")).lower() else "map" if "map" in hay or "wms" in fmt.lower() or "wmts" in fmt.lower() else "all"
            if source_type and source_type not in {"all",inferred}: continue
            records.append({"record_type":filename.removesuffix(".json"),"source_type":inferred,**item})
    providers=provider_catalogue().get("providers",[])
    if not source_type or source_type in {"all","research_provider","api"}:
        for p in providers:
            hay=" ".join(str(p.get(k,"")) for k in ("id","domain","name","access","url","data")).lower()
            if q and q not in hay: continue
            if domain and domain.lower() not in (str(p.get("domain",""))+" "+hay): continue
            records.append({"record_type":"provider","source_type":"research_provider",**p})
    return {"query":query,"domain":domain,"source_type":source_type,"total":len(records),"results":records,
      "notice":"Discovery metadata only. It does not establish endpoint availability, asset acquisition, licence clearance or scientific validity."}

def scrutinise_research(item: dict[str,Any]) -> dict:
    if not isinstance(item,dict): raise ValueError("research item must be an object")
    title=_text(item.get("title")); abstract=_text(item.get("abstract"))
    claims=item.get("claims",[]); methods=item.get("methods",[])
    sources=item.get("sources",[]); data=item.get("data",{})
    if not isinstance(claims,list) or len(claims)>100: raise ValueError("claims must be a list of at most 100")
    if not isinstance(methods,list) or len(methods)>100: raise ValueError("methods must be a list of at most 100")
    if not isinstance(sources,list) or len(sources)>200: raise ValueError("sources must be a list of at most 200")
    if not isinstance(data,dict): raise ValueError("data must be an object")
    issues=[]; checks=[]
    def issue(level,code,message): issues.append({"severity":level,"code":code,"message":message})
    if not title: issue("high","missing_title","Research title is missing.")
    if not abstract: issue("medium","missing_abstract","Abstract or research summary is missing.")
    if not methods: issue("high","missing_methods","Methods are absent; findings cannot be independently reproduced.")
    if not sources: issue("high","missing_sources","No sources/references were supplied.")
    elif not any(_text(s.get("doi")) or URL_RE.match(_text(s.get("url"))) for s in sources if isinstance(s,dict)):
        issue("high","unresolvable_reference_metadata","No source has a DOI or HTTP(S) reference URL.")
    if claims and not sources: issue("high","claims_without_sources","Claims have no supplied supporting references.")
    if not data: issue("medium","missing_data_provenance","No dataset, sampling or provenance metadata was supplied.")
    for i,s in enumerate(sources):
        if not isinstance(s,dict): issue("medium","malformed_source",f"Source {i} is not an object."); continue
        doi=_text(s.get("doi")); url=_text(s.get("url"))
        if doi and not DOI_RE.match(doi): issue("medium","doi_format_suspect",f"Source {i} DOI does not match a basic DOI syntax check.")
        if url and not URL_RE.match(url): issue("medium","url_scheme_invalid",f"Source {i} URL must use HTTP or HTTPS.")
        if not doi and not url: issue("medium","source_locator_missing",f"Source {i} has no DOI or URL.")
        if not _text(s.get("title")): issue("low","source_title_missing",f"Source {i} has no title metadata.")
    method_text=" ".join(str(x).lower() for x in methods)
    for token,code,msg in [
        ("sample","sample_size_unspecified","Check sample size, sampling frame and statistical power."),
        ("control","control_group_unspecified","If causal effects are claimed, assess control/comparator design."),
        ("uncertainty","uncertainty_unreported","Quantify measurement and model uncertainty."),
        ("validation","validation_unspecified","Independent validation or hold-out testing is not described."),
        ("bias","bias_assessment_unspecified","Assess selection, measurement and observer bias."),
        ("reproduc","reproducibility_unspecified","Provide code, parameters, versions and reproducible workflow.")
    ]:
        if token not in method_text: issue("medium",code,msg)
    if isinstance(item.get("claims"),list):
        for i,c in enumerate(claims):
            if isinstance(c,str) and any(w in c.lower() for w in ("causes","caused","leads to","results in","drives")):
                if not any(w in method_text for w in ("experiment","causal","quasi-experiment","counterfactual")):
                    issue("high","causal_language_without_design",f"Claim {i} uses causal wording but the supplied methods do not identify a causal design.")
    score=max(0,100-sum({"high":18,"medium":8,"low":2}[x["severity"]] for x in issues))
    checks.extend(["metadata completeness","reference locator syntax","methods completeness heuristic","causal-language/design consistency heuristic"])
    return {"title":title,"scrutiny_score":score,"issue_count":len(issues),"issues":issues,"checks":checks,
      "decision":"needs_major_revision" if any(x["severity"]=="high" for x in issues) else "needs_review" if issues else "ready_for_human_review",
      "limitations":["Heuristic screening is not peer review.","DOI syntax is not DOI resolution; URLs are not fetched.","No paper, dataset, statistical result or claim truth is verified by metadata checks alone."]}

def critique_research(item: dict[str,Any]) -> dict:
    result=scrutinise_research(item)
    claims=item.get("claims",[]) if isinstance(item,dict) else []
    sources=item.get("sources",[]) if isinstance(item,dict) else []
    methods=item.get("methods",[]) if isinstance(item,dict) else []
    data=item.get("data",{}) if isinstance(item,dict) else {}
    prompts=[
      "What alternative explanations could produce the observed pattern?",
      "Are spatial and temporal autocorrelation, pseudoreplication and scale effects addressed?",
      "Are confounders, sampling bias, missing data and measurement error assessed?",
      "Do the data support the spatial, temporal and population scope of each conclusion?",
      "Are uncertainty, sensitivity analysis and negative/null results reported?",
      "Can an independent analyst reproduce the workflow from the cited data, code, parameters and versions?"
    ]
    if any(any(w in str(c).lower() for w in ("causes","caused","effect","impact")) for c in claims):
        prompts.append("Does the design identify causality, or only association? What counterfactual/comparator is available?")
    if not data: prompts.append("Which raw datasets, sampling protocol, metadata, licence and QA records are needed to test the claims?")
    return {"scrutiny":result,"critical_questions":prompts,
      "potential_overreach":["Do not infer causation from correlation or co-location.","Do not generalise beyond the sampled place, season, taxa or population.","Do not treat satellite-derived proxies as direct field measurements.","Do not treat model fit or statistical significance as ecological importance."],
      "next_actions":["resolve and verify references","inspect source data and licences","reproduce key calculations","test alternative models and sensitivity","validate against independent observations","rewrite conclusions to match evidence strength"]}

