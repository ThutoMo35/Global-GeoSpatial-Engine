from app.services.planetary_health_intelligence import (
    assess_relative_safety, catalogue, combinatorial_signal_review,
    guardrail_assessment, trend_analysis, validate_observation, fetch_intermagnet_field,
)

def observation(value, when):
    return {"domain":"environmental","source":"test-source","observed_at":when,
            "metric":"rain_mm","value":value,"unit":"mm","location_id":"site-a"}

def test_catalogue_distinguishes_integrated_and_catalogued_sources():
    data=catalogue()
    statuses={x["id"]:x["status"] for x in data["sources"]["geomagnetic"]}
    assert statuses["noaa_swpc_kp"]=="integrated_on_demand"
    assert statuses["noaa_wmm2025"]=="catalogued_model"

def test_observation_requires_timezone_and_domain():
    item=validate_observation(observation(12,"2026-01-01T00:00:00+02:00"))
    assert item["domain"]=="environmental"
    bad=observation(12,"2026-01-01T00:00:00")
    try:
        validate_observation(bad)
        assert False
    except ValueError:
        pass

def test_trend_and_robust_outlier_screening():
    rows=[observation(v,f"2026-01-0{i+1}T00:00:00Z") for i,v in enumerate([1,2,3,4,5,100])]
    result=trend_analysis(rows)
    assert result["group_count"]==1
    assert result["groups"][0]["trend_status"]=="increasing"
    assert result["groups"][0]["outliers"]

def test_safe_zone_requires_coverage_and_uses_nonabsolute_label():
    assert assess_relative_safety({"flood":0.1})["status"]=="insufficient_evidence"
    factors={k:0.1 for k in ["flood","heat","fire","landslide","air_quality","biohazard","industrial"]}
    result=assess_relative_safety(factors)
    assert result["safe_zone_label"]=="lower_modelled_risk"
    assert "risk-free" in result["notice"] or "guarantee" in result["notice"]

def test_biohazard_alert_never_automatically_issues_official_warning():
    result=guardrail_assessment({"domain":"biohazard","source_status":"verified",
        "independent_sources":3,"laboratory_confirmed":True,
        "competent_authority_reviewed":True,"confidence":0.99})
    assert result["official_warning_authorised"] is False
    assert result["requires_human_review"] is True

def test_combinations_are_explicitly_non_causal():
    result=combinatorial_signal_review([{"domain":"vector_borne","factor":"rainfall","status":"rising"}])
    assert result["co_occurrence_counts"][0]["count"]==1
    assert "does not establish causality" in result["interpretation"]

def test_intermagnet_adapter_rejects_unbounded_or_invalid_requests_before_network():
    try:
        fetch_intermagnet_field("TOOLONG","2026-01-01T00:00:00Z","2026-01-02T00:00:00Z")
        assert False
    except ValueError:
        pass
    try:
        fetch_intermagnet_field("AAA","2026-01-01T00:00:00Z","2026-03-01T00:00:00Z")
        assert False
    except ValueError:
        pass
