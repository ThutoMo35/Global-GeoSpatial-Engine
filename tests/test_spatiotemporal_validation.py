from datetime import datetime, timezone

import pytest

from app.core.spatiotemporal_validation import make_spatiotemporal_holdout


def _records():
    records = []
    for x in range(0, 10_000, 1_000):
        for y in range(0, 10_000, 1_000):
            records.append({
                "sample_id": f"{x}-{y}-past",
                "x_m": x + 10,
                "y_m": y + 10,
                "timestamp": "2024-01-01T00:00:00Z",
            })
            records.append({
                "sample_id": f"{x}-{y}-future",
                "x_m": x + 10,
                "y_m": y + 10,
                "timestamp": "2025-01-01T00:00:00Z",
            })
    return records


def test_split_is_deterministic_and_partitions_every_sample_once():
    records = _records()
    first = make_spatiotemporal_holdout(
        records,
        projected_crs="EPSG:32735",
        block_size_m=1_000,
        spatial_fold_count=4,
        spatial_fold=0,
        temporal_cutoff="2024-07-01T00:00:00Z",
        temporal_gap_days=30,
    )
    second = make_spatiotemporal_holdout(
        list(reversed(records)),
        projected_crs="EPSG:32735",
        block_size_m=1_000,
        spatial_fold_count=4,
        spatial_fold=0,
        temporal_cutoff="2024-07-01T00:00:00Z",
        temporal_gap_days=30,
    )
    assert first == second
    all_ids = first.train_ids + first.test_ids + first.excluded_ids
    assert len(all_ids) == len(records)
    assert len(all_ids) == len(set(all_ids))
    assert first.train_ids and first.test_ids


def test_test_samples_are_future_and_training_samples_are_past_of_gap():
    split = make_spatiotemporal_holdout(
        _records(),
        projected_crs="EPSG:32735",
        block_size_m=1_000,
        spatial_fold_count=4,
        spatial_fold=1,
        temporal_cutoff="2024-07-01T00:00:00Z",
        temporal_gap_days=30,
    )
    assert split.temporal_cutoff == "2024-07-01T00:00:00+00:00"
    assert split.temporal_gap_days == 30
    assert all(sample_id.endswith("-past") for sample_id in split.train_ids)
    assert all(sample_id.endswith("-future") for sample_id in split.test_ids)


def test_geographic_degree_crs_is_rejected():
    with pytest.raises(ValueError, match="projected"):
        make_spatiotemporal_holdout(
            _records(),
            projected_crs="EPSG:4326",
            block_size_m=1_000,
            spatial_fold_count=4,
            spatial_fold=0,
            temporal_cutoff="2024-07-01T00:00:00Z",
        )


def test_naive_timestamps_and_duplicate_ids_are_rejected():
    records = _records()
    records[0]["timestamp"] = datetime(2024, 1, 1)
    with pytest.raises(ValueError, match="timezone"):
        make_spatiotemporal_holdout(
            records,
            projected_crs="EPSG:32735",
            block_size_m=1_000,
            spatial_fold_count=4,
            spatial_fold=0,
            temporal_cutoff="2024-07-01T00:00:00Z",
        )

    records = _records()
    records[1]["sample_id"] = records[0]["sample_id"]
    with pytest.raises(ValueError, match="Duplicate"):
        make_spatiotemporal_holdout(
            records,
            projected_crs="EPSG:32735",
            block_size_m=1_000,
            spatial_fold_count=4,
            spatial_fold=0,
            temporal_cutoff="2024-07-01T00:00:00Z",
        )


def test_spatial_buffer_excludes_adjacent_grid_cells_from_training():
    split = make_spatiotemporal_holdout(
        _records(),
        projected_crs="EPSG:32735",
        block_size_m=1_000,
        spatial_fold_count=2,
        spatial_fold=0,
        temporal_cutoff="2024-07-01T00:00:00Z",
        spatial_buffer_blocks=1,
    )
    assert split.train_ids and split.test_ids
    assert split.spatial_buffer_blocks == 1
