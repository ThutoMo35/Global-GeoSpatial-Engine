"""Deterministic spatial-and-forward-temporal holdouts for geospatial ML evaluation.

Coordinates must be supplied in a projected CRS whose horizontal axes are metres.
This module creates split indices only; it does not fit or score a model.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import math
from typing import Any, Mapping, Sequence

from pyproj import CRS


@dataclass(frozen=True)
class SpatialTemporalSplit:
    """Immutable sample-ID partition and auditable split configuration."""

    train_ids: tuple[str, ...]
    test_ids: tuple[str, ...]
    excluded_ids: tuple[str, ...]
    spatial_fold: int
    spatial_fold_count: int
    spatial_block_size_m: float
    spatial_buffer_blocks: int
    temporal_cutoff: str
    temporal_gap_days: float
    projected_crs: str


def _parse_timestamp(value: Any, sample_id: str) -> datetime:
    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, str):
        text = value.strip()
        if text.endswith("Z"):
            text = text[:-1] + "+00:00"
        try:
            parsed = datetime.fromisoformat(text)
        except ValueError as exc:
            raise ValueError(f"Sample {sample_id!r} has an invalid ISO-8601 timestamp") from exc
    else:
        raise ValueError(f"Sample {sample_id!r} timestamp must be datetime or ISO-8601 text")

    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"Sample {sample_id!r} timestamp must include a timezone")
    return parsed.astimezone(timezone.utc)


def _validate_projected_metre_crs(value: str) -> str:
    try:
        crs = CRS.from_user_input(value)
    except Exception as exc:
        raise ValueError("projected_crs must be a valid CRS identifier") from exc
    if not crs.is_projected:
        raise ValueError("projected_crs must be projected; geographic degrees are not accepted")
    axes = crs.axis_info[:2]
    if len(axes) != 2 or any(
        axis.unit_conversion_factor is None
        or not math.isclose(axis.unit_conversion_factor, 1.0, rel_tol=0.0, abs_tol=1e-12)
        for axis in axes
    ):
        raise ValueError("projected_crs horizontal axes must use metres")
    return crs.to_string()


def _fold_for_block(block_x: int, block_y: int, fold_count: int) -> int:
    digest = sha256(f"{block_x}:{block_y}".encode("ascii")).digest()
    return int.from_bytes(digest[:8], "big") % fold_count


def make_spatiotemporal_holdout(
    records: Sequence[Mapping[str, Any]],
    *,
    projected_crs: str,
    block_size_m: float,
    spatial_fold_count: int,
    spatial_fold: int,
    temporal_cutoff: str | datetime,
    temporal_gap_days: float = 0,
    spatial_buffer_blocks: int = 0,
) -> SpatialTemporalSplit:
    """Build a strict spatial-fold + forward-time holdout.

    Test = selected spatial fold at/after the cutoff.
    Train = other spatial folds before cutoff minus the temporal gap, and
    outside the optional Chebyshev buffer around every held-out grid block.
    All remaining records are excluded, never silently reassigned.
    """
    if not records:
        raise ValueError("records must not be empty")
    if (
        isinstance(block_size_m, bool)
        or not isinstance(block_size_m, (int, float))
        or not math.isfinite(block_size_m)
        or block_size_m <= 0
    ):
        raise ValueError("block_size_m must be a finite positive number")
    if (
        isinstance(spatial_fold_count, bool)
        or not isinstance(spatial_fold_count, int)
        or spatial_fold_count < 2
    ):
        raise ValueError("spatial_fold_count must be an integer >= 2")
    if (
        isinstance(spatial_fold, bool)
        or not isinstance(spatial_fold, int)
        or not 0 <= spatial_fold < spatial_fold_count
    ):
        raise ValueError("spatial_fold must be within [0, spatial_fold_count)")
    if (
        isinstance(spatial_buffer_blocks, bool)
        or not isinstance(spatial_buffer_blocks, int)
        or spatial_buffer_blocks < 0
    ):
        raise ValueError("spatial_buffer_blocks must be a non-negative integer")
    if (
        isinstance(temporal_gap_days, bool)
        or not isinstance(temporal_gap_days, (int, float))
        or not math.isfinite(temporal_gap_days)
        or temporal_gap_days < 0
    ):
        raise ValueError("temporal_gap_days must be a finite non-negative number")

    crs_text = _validate_projected_metre_crs(projected_crs)
    cutoff = _parse_timestamp(temporal_cutoff, "temporal_cutoff")
    train_boundary = cutoff - timedelta(days=temporal_gap_days)

    parsed: list[tuple[str, int, int, datetime]] = []
    seen: set[str] = set()
    for index, record in enumerate(records):
        if not isinstance(record, Mapping):
            raise ValueError(f"Record at index {index} must be a mapping")
        sample_id = record.get("sample_id")
        if not isinstance(sample_id, str) or not sample_id.strip():
            raise ValueError(f"Record at index {index} requires a non-empty string sample_id")
        if sample_id in seen:
            raise ValueError(f"Duplicate sample_id: {sample_id}")
        seen.add(sample_id)

        x, y = record.get("x_m"), record.get("y_m")
        if (
            isinstance(x, bool) or isinstance(y, bool)
            or not isinstance(x, (int, float)) or not isinstance(y, (int, float))
            or not math.isfinite(x) or not math.isfinite(y)
        ):
            raise ValueError(f"Sample {sample_id!r} requires finite projected x_m and y_m coordinates")

        block_x = math.floor(x / block_size_m)
        block_y = math.floor(y / block_size_m)
        parsed.append((sample_id, block_x, block_y, _parse_timestamp(record.get("timestamp"), sample_id)))

    held_blocks = {
        (bx, by)
        for _, bx, by, _ in parsed
        if _fold_for_block(bx, by, spatial_fold_count) == spatial_fold
    }
    buffered_blocks = {
        (bx + dx, by + dy)
        for bx, by in held_blocks
        for dx in range(-spatial_buffer_blocks, spatial_buffer_blocks + 1)
        for dy in range(-spatial_buffer_blocks, spatial_buffer_blocks + 1)
    }

    train: list[str] = []
    test: list[str] = []
    excluded: list[str] = []
    for sample_id, bx, by, timestamp in parsed:
        block = (bx, by)
        if block in held_blocks and timestamp >= cutoff:
            test.append(sample_id)
        elif (
            block not in buffered_blocks
            and _fold_for_block(bx, by, spatial_fold_count) != spatial_fold
            and timestamp < train_boundary
        ):
            train.append(sample_id)
        else:
            excluded.append(sample_id)

    if not train:
        raise ValueError("Split produced no training samples; revise folds, block size or cutoff")
    if not test:
        raise ValueError("Split produced no test samples; revise fold or temporal cutoff")

    return SpatialTemporalSplit(
        train_ids=tuple(sorted(train)),
        test_ids=tuple(sorted(test)),
        excluded_ids=tuple(sorted(excluded)),
        spatial_fold=spatial_fold,
        spatial_fold_count=spatial_fold_count,
        spatial_block_size_m=float(block_size_m),
        spatial_buffer_blocks=spatial_buffer_blocks,
        temporal_cutoff=cutoff.isoformat(),
        temporal_gap_days=float(temporal_gap_days),
        projected_crs=crs_text,
    )
