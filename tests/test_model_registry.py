import json
import math
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def _catalogue():
    return json.loads((ROOT / "catalog" / "models.json").read_text(encoding="utf-8"))


def _mycelianet_parameter_counts(config):
    input_dim = config["input_dim"]
    fiber_dim = config["fiber_dim"]
    num_trees = config["num_trees"]
    tree_depth = config["tree_depth"]
    num_classes = config["num_classes"]

    fiber = fiber_dim * input_dim + fiber_dim * fiber_dim
    tau = (input_dim + fiber_dim) * fiber_dim + fiber_dim
    tree_splits = num_trees * (fiber_dim * 2) * tree_depth
    tree_leaves = num_trees * (2 ** tree_depth) * num_classes
    ternary = fiber + tree_splits
    full_precision = tau + tree_leaves
    return {
        "total": ternary + full_precision,
        "ternary": ternary,
        "full_precision": full_precision,
    }


def test_model_catalogue_has_unique_ids_and_required_provenance():
    catalogue = _catalogue()
    models = catalogue["models"]
    ids = [model["id"] for model in models]
    assert len(ids) == len(set(ids))
    assert catalogue["catalog_version"] == "1.2.0"
    for model in models:
        assert model["weights"]["licence"]
        assert model["code_licence"]
        assert model["training_data_licence"]
        assert model["evaluation"]["gge_status"] == "not_evaluated"
        assert model["production_eligible"] is False
        assert model["status"] == "research_watchlist"
        assert model["evidence"]
        if model.get("model_kind") == "research_prototype_source_only":
            assert model["weights"]["uri"] is None
            assert model["source_provenance"]["provenance_status"] == "not_independently_verified"
        else:
            assert model["weights"]["uri"].startswith("https://")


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


def test_mycelianet_is_source_only_and_not_approved_for_execution():
    model = next(
        item
        for item in _catalogue()["models"]
        if item["id"] == "mycelianet_neuro_symbolic_fiber_graph"
    )
    assert model["model_kind"] == "research_prototype_source_only"
    assert model["weights"]["uri"] is None
    assert model["source_provenance"]["source_type"] == "user_supplied_conversation"
    assert "Not declared" in model["code_licence"]
    assert "Not supplied" in model["training_data_licence"]
    assert "Not cleared" in model["commercial_use"]
    assert model["runtime_dependency"].startswith("PyTorch")
    assert model["evaluation"]["gge_status"] == "not_evaluated"
    assert model["production_eligible"] is False
    assert "no pretrained weights" in model["weights"]["licence"].lower()


def test_mycelianet_parameter_claims_are_corrected_for_reference_configuration():
    model = next(
        item
        for item in _catalogue()["models"]
        if item["id"] == "mycelianet_neuro_symbolic_fiber_graph"
    )
    config = model["reference_configuration"]
    counts = _mycelianet_parameter_counts(config)
    assessment = model["parameter_assessment"]
    assert counts["total"] == assessment["trainable_parameters"] == 1936
    assert counts["ternary"] == assessment["ternary_layer_parameters"] == 1056
    assert counts["full_precision"] == assessment["non_ternary_parameters"] == 880
    assert assessment["fp32_parameter_bytes"] == 1936 * 4
    assert assessment["fp32_parameter_bytes"] == 7744
    assert math.isclose(math.log2(3), 1.584962500721156, rel_tol=1e-12)


def test_no_registry_model_is_automatically_production_eligible():
    assert all(
        model["production_eligible"] is False
        for model in _catalogue()["models"]
    )



def test_terramind_tiny_registry_separates_model_and_training_data_rights():
    model = next(
        item
        for item in _catalogue()["models"]
        if item["id"] == "ibm_esa_terramind_1_0_tiny"
    )
    assert model["weights"]["licence"].startswith("Apache-2.0")
    assert model["code_licence"].startswith("Apache-2.0")
    assert "CC-BY-SA-4.0" in model["training_data_licence"]
    assert "Copernicus WorldDEM-30" in model["training_data_licence"]
    assert "not cleared" in model["commercial_use"].lower()
    assert "212 MB" in model["hardware_assessment"]
    assert model["evaluation"]["gge_status"] == "not_evaluated"
    assert model["production_eligible"] is False
    assert model["status"] == "research_watchlist"
    assert "spatially blocked Botswana/SADC holdouts" in model["evaluation"]["required_gates"]
    assert model["evidence"]["dataset"].endswith("/TerraMesh")
