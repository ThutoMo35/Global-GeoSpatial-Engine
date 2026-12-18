import pytest
from app.services.ecological_research import ecological_theory_catalogue, apply_ecological_model

def test_theory_catalogue_distinguishes_kinds():
    result=ecological_theory_catalogue()
    kinds={x["kind"] for x in result["concepts"]}
    assert {"physical law","hypothesis","theory","mathematical model","ecological principle"}.issubset(kinds)

def test_logistic_growth_derivative():
    result=apply_ecological_model("LOGISTIC_GROWTH",{"population":50,"intrinsic_growth_rate":0.2,"carrying_capacity":100})
    assert result["instantaneous_population_rate"] == pytest.approx(5)

def test_exponential_growth_derivative():
    result=apply_ecological_model("EXPONENTIAL_GROWTH",{"population":20,"intrinsic_growth_rate":0.1})
    assert result["instantaneous_population_rate"] == pytest.approx(2)

def test_lotka_volterra_derivatives():
    result=apply_ecological_model("LOTKA_VOLTERRA",{"prey":10,"predator":2,"prey_growth_rate":1,"predation_rate":0.1,"predator_conversion_efficiency":0.5,"predator_mortality_rate":0.2})
    assert result["prey_rate"] == pytest.approx(-10)
    assert result["predator_rate"] == pytest.approx(0.6)

def test_logistic_rejects_invalid_capacity():
    with pytest.raises(ValueError):
        apply_ecological_model("LOGISTIC_GROWTH",{"population":10,"intrinsic_growth_rate":0.2,"carrying_capacity":0})
