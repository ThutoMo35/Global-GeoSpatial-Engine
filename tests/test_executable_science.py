import pytest
from app.services.executable_science import execute_algorithm, list_algorithms, median_mad_screen
from app.services.data_providers import provider_catalogue


def test_executable_darcy_flow_registry():
    result=execute_algorithm("GGE-MATH-001",{
        "hydraulic_conductivity":1e-5,"area":10,"head_drop":2,"flow_length":100
    })
    assert result["execution"]=="completed"
    assert result["result"]["discharge_m3_s"]==pytest.approx(2e-6)


def test_registry_does_not_execute_unregistered_or_arbitrary_code():
    with pytest.raises(ValueError):
        execute_algorithm("__import__('os').system('id')",{})
    with pytest.raises(ValueError):
        execute_algorithm("GGE-MATH-001",{"hydraulic_conductivity":1e-5})


def test_mad_screen_zero_mad_and_preserves_values():
    result=median_mad_screen([1,1,1,1,100])
    assert result["outlier_indices"]==[4]
    assert result["source_values_modified"] is False


def test_land_marine_atmosphere_provider_licensing_metadata():
    result=provider_catalogue()
    assert {p["domain"] for p in result["providers"]}=={"land","marine","atmosphere"}
    assert all(p.get("licence") and p.get("attribution") and p.get("status") for p in result["providers"])
    assert provider_catalogue("marine")["total"]>=3


def test_provider_domain_validation():
    with pytest.raises(ValueError):
        provider_catalogue("space")
