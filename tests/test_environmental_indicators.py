import pytest
from app.services.environmental_indicators import calculate, catalogue

def test_ndvi_known_value():
    assert calculate("ndvi",{"nir":0.8,"red":0.2})["value"] == pytest.approx(0.6)

def test_evi_known_value():
    expected=2.5*(0.8-0.2)/(0.8+6*0.2-7.5*0.1+1)
    assert calculate("evi",{"nir":0.8,"red":0.2,"blue":0.1})["value"] == pytest.approx(expected)

def test_rainfall_anomaly_and_percent_normal():
    assert calculate("rainfall_anomaly_z",{"observed":40,"baseline_mean":80,"baseline_sd":20})["value"] == -2
    assert calculate("rainfall_percent_normal",{"observed":40,"baseline_mean":80})["value"] == 50

def test_aridity_ratio_requires_positive_pet():
    with pytest.raises(ValueError): calculate("aridity_ratio",{"precipitation":100,"pet":0})

def test_zero_denominator_rejected():
    with pytest.raises(ValueError): calculate("ndvi",{"nir":0.2,"red":-0.2})

def test_invalid_nonfinite_input_rejected():
    with pytest.raises(ValueError): calculate("ndvi",{"nir":float("nan"),"red":0.1})

def test_soil_texture_balance_and_water_ionic_balance():
    assert calculate("soil_texture_balance",{"sand":40,"silt":35,"clay":25})["value"] == 100
    assert calculate("water_ionic_balance_error",{"cations":5,"anions":5})["value"] == 0

def test_shannon_diversity():
    assert calculate("shannon_diversity",{"counts":[10,10]})["value"] == pytest.approx(0.69314718056)

def test_catalogue_has_domains_and_unique_ids():
    items=catalogue()["indicators"]
    ids=[item["id"] for item in items]
    assert len(ids)==len(set(ids))
    assert {"vegetation","climate","soil","water_quality","biodiversity"}.issubset({item["domain"] for item in items})
