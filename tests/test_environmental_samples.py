from app.services.environmental_samples import (
    screen_sample_batch, soil_test_catalogue, water_composition_catalogue,
)


def soil_sample():
    return {
        "sample_id": "SOIL-001", "collected_at": "2026-12-14T08:00:00Z",
        "latitude": -24.65, "longitude": 25.91, "soil_depth": "0-15 cm",
        "laboratory": "Example laboratory", "method": "reported method",
        "results": [
            {"analyte": "pH", "value": 6.4, "unit": "pH units", "method": "1:2.5 soil-water"},
            {"analyte": "available_phosphorus", "value": 12.5, "unit": "mg/kg", "detection_limit": 0.1},
            {"analyte": "organic_carbon", "value": 0.8, "unit": "%"},
        ],
    }


def water_sample():
    return {
        "sample_id": "WATER-001", "collected_at": "2026-12-14T09:00:00+02:00",
        "latitude": -24.65, "longitude": 25.91,
        "water_body": "Borehole BH-01", "sample_point": "Raw water outlet",
        "results": [
            {"analyte": "pH", "value": 7.2, "unit": "pH units"},
            {"analyte": "calcium", "value": 32, "unit": "mg/L"},
            {"analyte": "chloride", "value": 18, "unit": "mg/L"},
            {"analyte": "nitrate", "value": 2.1, "unit": "mg/L"},
        ],
    }


def test_soil_test_batch_accepts_structured_lab_results():
    result = screen_sample_batch([soil_sample()], "soil")
    assert result["accepted"] == 1
    assert result["quarantined"] == 0
    assert soil_test_catalogue()["matrix"] == "soil"


def test_water_composition_batch_accepts_major_ions_and_nutrients():
    result = screen_sample_batch([water_sample()], "water")
    assert result["accepted"] == 1
    assert water_composition_catalogue()["matrix"] == "water"


def test_sample_ingestion_quarantines_bad_values_and_duplicate_ids():
    bad = soil_sample()
    bad["results"][0]["value"] = float("nan")
    duplicate = soil_sample()
    result = screen_sample_batch([bad, duplicate], "soil")
    assert result["quarantined"] == 2
    assert any("invalid_value" in reason for reason in result["records"][0]["reasons"])
    assert "duplicate_sample_id_in_batch" in result["records"][1]["reasons"]


def test_sample_matrix_metadata_is_required():
    record = water_sample()
    del record["water_body"]
    result = screen_sample_batch([record], "water")
    assert result["quarantined"] == 1
    assert any("water_body" in reason for reason in result["records"][0]["reasons"])
