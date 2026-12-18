#!/usr/bin/env python3
"""Validate GGE's rights-aware reference dataset catalogue using the stdlib only."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

REQUIRED = {
    "id", "name", "provider", "url", "themes", "geography",
    "temporal_coverage", "formats", "licence_status", "licence_notes",
    "acquisition", "test_role", "status",
}
ALLOWED_STATUS = {"catalogued_not_acquired", "acquired_pending_validation", "validated_fixture"}
BLOCKING_LICENCE_TERMS = ("review_required", "unknown", "unverified", "restricted")


def validate_catalog(payload: dict) -> list[str]:
    errors: list[str] = []
    if not isinstance(payload, dict) or not isinstance(payload.get("datasets"), list):
        return ["catalogue must be an object containing a datasets array"]
    if not payload.get("schema_version"):
        errors.append("schema_version is required")
    seen: set[str] = set()
    for index, dataset in enumerate(payload["datasets"]):
        prefix = f"datasets[{index}]"
        if not isinstance(dataset, dict):
            errors.append(f"{prefix} must be an object")
            continue
        missing = sorted(REQUIRED - dataset.keys())
        if missing:
            errors.append(f"{prefix} missing fields: {', '.join(missing)}")
            continue
        dataset_id = dataset["id"]
        if not isinstance(dataset_id, str) or not dataset_id.strip():
            errors.append(f"{prefix}.id must be a non-empty string")
        elif dataset_id in seen:
            errors.append(f"duplicate dataset id: {dataset_id}")
        else:
            seen.add(dataset_id)
        for field in ("themes", "formats", "test_role"):
            if not isinstance(dataset[field], list) or not dataset[field]:
                errors.append(f"{prefix}.{field} must be a non-empty list")
        for field in ("url", "licence_status", "licence_notes", "acquisition"):
            if not isinstance(dataset[field], str) or not dataset[field].strip():
                errors.append(f"{prefix}.{field} must be a non-empty string")
        if dataset.get("status") not in ALLOWED_STATUS:
            errors.append(f"{prefix}.status must be one of {sorted(ALLOWED_STATUS)}")
        # A catalogue record may be used to plan tests even while rights are
        # unresolved, but it must never be marked as an acquired fixture.
        licence = str(dataset.get("licence_status", "")).lower()
        if any(term in licence for term in BLOCKING_LICENCE_TERMS):
            if dataset.get("status") == "validated_fixture":
                errors.append(f"{prefix} has unresolved/restricted licence but is marked validated_fixture")
    policy = payload.get("policy", {})
    for key in ("raw_data_immutable", "never_commit_bulk_or_restricted_data",
                "preserve_source_metadata_and_checksums", "unknown_licence_blocks_redistribution",
                "public_access_does_not_imply_commercial_reuse",
                "flagged_observations_are_never_auto_deleted"):
        if policy.get(key) is not True:
            errors.append(f"policy.{key} must be true")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", default="catalog/reference_datasets.json")
    args = parser.parse_args()
    path = Path(args.catalog)
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: cannot read valid JSON from {path}: {exc}", file=sys.stderr)
        return 2
    errors = validate_catalog(payload)
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print(f"OK: {len(payload['datasets'])} reference dataset records validated")
    print("NOTE: catalogue validation does not mean data was downloaded or licence-cleared.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
