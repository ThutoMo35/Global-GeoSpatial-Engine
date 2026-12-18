from datetime import datetime, timedelta, timezone

import pytest

from app.services.offline_navigation import (
    OfflineManifestError,
    validate_offline_package_manifest,
)


def _iso(value):
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _manifest(now=None):
    now = now or datetime.now(timezone.utc)
    return {
        "schema_version": "1.0.0",
        "package_id": "bw-gaborone-road-v1",
        "created_at": _iso(now - timedelta(days=1)),
        "expires_at": _iso(now + timedelta(days=14)),
        "max_offline_age_days": 30,
        "region": {"name": "Gaborone test region", "bbox": [25.7, -24.8, 26.1, -24.5]},
        "routing_engine": {
            "id": "valhalla",
            "version": "3.9.3",
            "profile": "car",
            "graph_built_at": _iso(now - timedelta(days=1)),
            "graph_sha256": "a" * 64,
        },
        "sources": [
            {
                "provider_id": "osm",
                "dataset_id": "botswana-extract",
                "dataset_version": "2026-12-15T00:00:00Z",
                "source_updated_at": _iso(now - timedelta(days=2)),
                "retrieved_at": _iso(now - timedelta(days=1)),
                "licence_id": "ODbL-1.0",
                "attribution": "© OpenStreetMap contributors",
                "offline_use_allowed": True,
                "redistribution_allowed": False,
            }
        ],
        "assets": [
            {
                "path": "tiles/gaborone.pmtiles",
                "media_type": "application/vnd.pmtiles",
                "size_bytes": 1024,
                "sha256": "b" * 64,
            },
            {
                "path": "routing/graph.bin",
                "media_type": "application/octet-stream",
                "size_bytes": 2048,
                "sha256": "c" * 64,
            },
        ],
    }


def test_fresh_manifest_is_metadata_valid_but_not_offline_ready():
    now = datetime(2026, 12, 16, 8, 0, tzinfo=timezone.utc)
    result = validate_offline_package_manifest(_manifest(now), now=now)
    assert result["validation_status"] == "metadata_valid"
    assert result["freshness"]["status"] == "fresh"
    assert result["rights"]["status"] == "declared_offline_use_permitted_unverified"
    assert result["integrity"]["status"] == "not_verified"
    assert result["integrity"]["asset_count"] == 2
    assert result["offline_route_ready"] is False


def test_expired_package_is_not_reported_fresh():
    now = datetime.now(timezone.utc)
    manifest = _manifest(now)
    manifest["expires_at"] = _iso(now - timedelta(seconds=1))
    result = validate_offline_package_manifest(manifest, now=now)
    assert result["freshness"]["status"] == "expired"
    assert "package_expiry_reached" in result["freshness"]["reasons"]


def test_stale_source_and_graph_are_reported_independently():
    now = datetime.now(timezone.utc)
    manifest = _manifest(now)
    manifest["sources"][0]["source_updated_at"] = _iso(now - timedelta(days=31))
    manifest["routing_engine"]["graph_built_at"] = _iso(now - timedelta(days=45))
    result = validate_offline_package_manifest(manifest, now=now)
    assert result["freshness"]["status"] == "stale"
    assert "one_or_more_source_datasets_exceed_max_offline_age" in result["freshness"]["reasons"]
    assert "routing_graph_exceeds_max_offline_age" in result["freshness"]["reasons"]


def test_rights_gate_fails_closed_when_offline_use_is_not_declared():
    manifest = _manifest()
    manifest["sources"][0]["offline_use_allowed"] = False
    result = validate_offline_package_manifest(manifest)
    assert result["rights"]["status"] == "blocked_or_unknown"
    assert result["offline_route_ready"] is False


@pytest.mark.parametrize(
    "path",
    [
        "../tiles.pmtiles",
        "/tiles.pmtiles",
        "C:/tiles.pmtiles",
        "tiles\\map.pmtiles",
        "tiles//map.pmtiles",
    ],
)
def test_unsafe_asset_paths_are_rejected(path):
    manifest = _manifest()
    manifest["assets"][0]["path"] = path
    with pytest.raises(OfflineManifestError, match="asset.path"):
        validate_offline_package_manifest(manifest)


def test_duplicate_asset_paths_are_rejected_case_insensitively():
    manifest = _manifest()
    manifest["assets"].append(
        {**manifest["assets"][0], "path": "TILES/GABORONE.PMTILES"}
    )
    with pytest.raises(OfflineManifestError, match="unique"):
        validate_offline_package_manifest(manifest)


def test_naive_timestamps_and_invalid_bounding_boxes_are_rejected():
    manifest = _manifest()
    manifest["created_at"] = "2026-12-15T08:00:00"
    with pytest.raises(OfflineManifestError, match="timezone"):
        validate_offline_package_manifest(manifest)
    manifest = _manifest()
    manifest["region"]["bbox"] = [25.7, -24.8, 25.6, -24.5]
    with pytest.raises(OfflineManifestError, match="west < east"):
        validate_offline_package_manifest(manifest)


def test_future_source_timestamp_and_invalid_hash_are_rejected():
    now = datetime.now(timezone.utc)
    manifest = _manifest(now)
    manifest["sources"][0]["source_updated_at"] = _iso(now + timedelta(days=1))
    with pytest.raises(OfflineManifestError, match="future"):
        validate_offline_package_manifest(manifest, now=now)
    manifest = _manifest(now)
    manifest["sources"][0]["retrieved_at"] = _iso(now + timedelta(days=1))
    with pytest.raises(OfflineManifestError, match="future"):
        validate_offline_package_manifest(manifest, now=now)
    manifest = _manifest(now)
    manifest["assets"][0]["sha256"] = "not-a-hash"
    with pytest.raises(OfflineManifestError, match="SHA-256"):
        validate_offline_package_manifest(manifest, now=now)


def test_package_asset_size_budget_is_enforced():
    manifest = _manifest()
    manifest["assets"] = [
        {
            **manifest["assets"][0],
            "path": f"tile-{index}.pmtiles",
            "size_bytes": 2 * 1024**3,
        }
        for index in range(11)
    ]
    with pytest.raises(OfflineManifestError, match="20 GiB"):
        validate_offline_package_manifest(manifest)
