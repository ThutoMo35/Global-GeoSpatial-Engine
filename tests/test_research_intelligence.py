import pytest
from app.services.research_intelligence import discover, scrutinise_research, critique_research

def test_discovery_finds_raster_catalogue():
    result=discover(query="CHIRPS",source_type="raster")
    assert result["total"] >= 1
    assert any(x["id"]=="chirps_v3" for x in result["results"])

def test_discovery_rejects_unknown_filter():
    with pytest.raises(ValueError): discover(domain="made-up")

def test_scrutiny_flags_missing_methods_and_sources():
    result=scrutinise_research({"title":"Example","claims":["X causes Y"]})
    codes={x["code"] for x in result["issues"]}
    assert "missing_methods" in codes
    assert "missing_sources" in codes

def test_scrutiny_does_not_claim_doi_resolved():
    result=scrutinise_research({"title":"A","methods":["sampling","validation","uncertainty","bias","reproducibility"],"sources":[{"doi":"10.1234/example","title":"Paper"}],"data":{"dataset":"x"}})
    assert any("DOI resolution" in x for x in result["limitations"])

def test_critique_adds_causal_questions():
    result=critique_research({"claims":["X causes Y"],"methods":["correlational survey"]})
    assert any("causality" in x.lower() for x in result["critical_questions"])
