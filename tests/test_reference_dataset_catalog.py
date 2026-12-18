import json
from pathlib import Path

from scripts.validate_reference_datasets import validate_catalog


def load_catalog():
    path = Path(__file__).resolve().parents[1] / "catalog" / "reference_datasets.json"
    return json.loads(path.read_text(encoding="utf-8"))


def test_reference_dataset_catalog_has_unique_well_formed_records():
    payload = load_catalog()
    assert validate_catalog(payload) == []
    ids = [item["id"] for item in payload["datasets"]]
    assert len(ids) == len(set(ids))
    assert len(ids) >= 10


def test_catalog_rejects_duplicate_dataset_ids():
    payload = load_catalog()
    payload["datasets"].append(dict(payload["datasets"][0]))
    errors = validate_catalog(payload)
    assert any("duplicate dataset id" in error for error in errors)


def test_unresolved_licence_cannot_be_marked_validated_fixture():
    payload = load_catalog()
    record = next(item for item in payload["datasets"] if item["id"] == "noaa_ghcnd")
    record["status"] = "validated_fixture"
    errors = validate_catalog(payload)
    assert any("unresolved/restricted licence" in error for error in errors)


def test_policy_protects_raw_data_and_prevents_automatic_deletion():
    payload = load_catalog()
    payload["policy"]["flagged_observations_are_never_auto_deleted"] = False
    errors = validate_catalog(payload)
    assert any("flagged_observations_are_never_auto_deleted" in error for error in errors)
