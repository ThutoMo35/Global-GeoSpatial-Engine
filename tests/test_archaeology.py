import pytest
from app.services.archaeology import provider_catalog, search_archaeology
def test_provider_catalog_marks_unverified_adapters():
    providers={p["id"]:p for p in provider_catalog()["providers"]}
    assert providers["open_context"]["status"]=="api_available"
    assert providers["ariadne"]["status"]=="catalogue_discovery_only"
def test_query_and_limit_validation():
    with pytest.raises(ValueError): search_archaeology("open_context"," ")
    with pytest.raises(ValueError): search_archaeology("open_context","pottery",limit=100)
def test_bbox_validation_happens_before_network():
    with pytest.raises(ValueError): search_archaeology("open_context","pottery",bbox="500,0,600,1")
def test_unknown_provider_is_rejected():
    with pytest.raises(ValueError): search_archaeology("mystery","pottery")
