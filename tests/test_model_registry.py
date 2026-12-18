import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def _catalogue():
    return json.loads((ROOT / "catalog" / "models.json").read_text(encoding="utf-8"))


def test_model_catalogue_has_unique_ids_and_required_provenance():
    catalogue = _catalogue()
    models = catalogue["models"]
    ids = [model["id"] for model in models]
    assert len(ids) == len(set(ids))
    assert catalogue["catalog_version"] == "1.0.0"
    for model in models:
        assert model["weights"]["uri"].startswith("https://")
        assert model["weights"]["licence"]
        assert model["code_licence"]
        assert model["training_data_licence"]
        assert model["evaluation"]["gge_status"] == "not_evaluated"
        assert model["production_eligible"] is False
        assert model["status"] == "research_watchlist"
        assert model["evidence"]


def test_aurora_code_and_weights_licence_are_separate_from_commercial_clearance():
    model = next(item for item in _catalogue()["models"] if item["id"] == "microsoft_aurora_1_5")
    assert model["code_licence"] == "MIT"
    assert model["weights"]["licence"].startswith("MIT")
    assert "contact Microsoft" in model["commercial_use"]
    assert any("ensemble" in key for key in model["weights"]["artifact_sizes"])


def test_prithvi_registry_records_multispectral_input_contract():
    model = next(
        item
        for item in _catalogue()["models"]
        if item["id"] == "ibm_nasa_prithvi_eo_2_0_600m_tl"
    )
    assert model["weights"]["licence"].startswith("Apache-2.0")
    assert len(model["input_contract"]["band_ids"]) == 6
    assert "temporal holdouts" in model["evaluation"]["required_gates"]


def test_geocore_registry_separates_weight_and_training_data_licences():
    model = next(item for item in _catalogue()["models"] if item["id"] == "kaist_geocore_9b")
    assert model["weights"]["licence"].startswith("Apache-2.0")
    assert "CC BY-NC-ND 4.0" in model["training_data_licence"]
    assert "41 GB" in model["hardware_assessment"]
    assert "Synthetic" in model["output_contract"]


def test_no_registry_model_is_automatically_production_eligible():
    assert all(
        model["production_eligible"] is False
        for model in _catalogue()["models"]
    )
