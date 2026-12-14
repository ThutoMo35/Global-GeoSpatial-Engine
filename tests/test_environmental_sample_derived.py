import pytest
from app.services.environmental_samples import derive_soil_indicators, derive_water_chemistry


def test_water_hardness_sar_and_charge_balance_are_calculated_from_mg_l():
    sample = {"sample_id": "W-1", "results": [
        {"analyte": "calcium", "value": 40, "unit": "mg/L"},
        {"analyte": "magnesium", "value": 12, "unit": "mg/L"},
        {"analyte": "sodium", "value": 23, "unit": "mg/L"},
        {"analyte": "chloride", "value": 35.453, "unit": "mg/L"},
        {"analyte": "bicarbonate", "value": 61.0168, "unit": "mg/L"},
        {"analyte": "sulphate", "value": 48.03, "unit": "mg/L"},
    ]}
    result = derive_water_chemistry(sample)
    assert result["derived"]["total_hardness_as_caco3_mg_l"] == pytest.approx(149.8, rel=.01)
    assert result["derived"]["sodium_adsorption_ratio"] > 0
    assert "charge_balance_error_percent" in result["derived"]
    assert result["source_results_modified"] is False


def test_water_chemistry_rejects_incompatible_units():
    sample = {"results": [
        {"analyte": "calcium", "value": 40, "unit": "mmol/L"},
        {"analyte": "magnesium", "value": 12, "unit": "mg/L"},
        {"analyte": "sodium", "value": 23, "unit": "mg/L"},
    ]}
    with pytest.raises(ValueError):
        derive_water_chemistry(sample)


def test_soil_texture_balance_and_esp():
    sample = {"sample_id": "S-1", "results": [
        {"analyte": "sand", "value": 40, "unit": "%"},
        {"analyte": "silt", "value": 35, "unit": "%"},
        {"analyte": "clay", "value": 25, "unit": "%"},
        {"analyte": "exchangeable_sodium", "value": 1.2, "unit": "cmolc/kg"},
        {"analyte": "cation_exchange_capacity", "value": 12, "unit": "cmolc/kg"},
    ]}
    result = derive_soil_indicators(sample)
    assert result["derived"]["texture_fraction_balance_error_percent"] == pytest.approx(0)
    assert result["derived"]["exchangeable_sodium_percentage"] == pytest.approx(10)
    assert result["source_results_modified"] is False


def test_soil_texture_rejects_fraction_total_outside_individual_ranges():
    sample = {"results": [
        {"analyte": "sand", "value": 80, "unit": "%"},
        {"analyte": "silt", "value": 80, "unit": "%"},
        {"analyte": "clay", "value": 20, "unit": "%"},
    ]}
    result = derive_soil_indicators(sample)
    assert result["derived"]["texture_fraction_balance_error_percent"] == pytest.approx(80)
    assert any("not assigned a textural class" in warning for warning in result["warnings"])
