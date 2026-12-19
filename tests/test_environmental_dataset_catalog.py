import json
from pathlib import Path


def test_environmental_dataset_catalog_is_unique_and_uses_known_states():
    path = Path(__file__).parents[1] / "catalog" / "environmental_datasets.json"
    catalog = json.loads(path.read_text(encoding="utf-8"))
    datasets = catalog["datasets"]
    ids = [item["id"] for item in datasets]
    allowed_states = set(catalog["status_legend"])

    assert len(ids) == len(set(ids))
    assert all(item["status"] in allowed_states for item in datasets)


def test_clms_global_land_cover_record_preserves_scope_and_quality_limits():
    path = Path(__file__).parents[1] / "catalog" / "environmental_datasets.json"
    catalog = json.loads(path.read_text(encoding="utf-8"))
    record = next(
        item for item in catalog["datasets"]
        if item["id"] == "copernicus_clms_global_landcover_2020_10m"
    )

    assert record["coverage"] == "global"
    assert record["resolution"] == "10 m"
    assert "2020" in record["temporal"]
    assert record["status"] == "catalogue_verified"
    assert "thematic-accuracy figure is pending update" in record["checks"]
    assert "attribution" in record["access"]
