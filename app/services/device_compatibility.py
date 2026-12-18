"""Conservative vehicle compatibility assessment; never probes or controls a vehicle."""
from __future__ import annotations

from typing import Any

_REQUIRED_IDENTITY_TEXT = (
    "make",
    "model",
    "region",
    "head_unit_manufacturer",
    "head_unit_model",
    "head_unit_part_number",
    "head_unit_os",
    "firmware",
)
_CAPABILITY_FIELDS = (
    "android_auto_support",
    "android_automotive_os_support",
    "carplay_support",
    "usb_data_support",
    "external_gnss_support",
)
_CONNECTION_FIELDS = ("android_auto_connection", "carplay_connection")
_ALLOWED_SUPPORT = {"supported", "unsupported", "unknown"}
_ALLOWED_CONNECTION = {"wired", "wireless", "both", "unsupported", "unknown"}


def _reported_status(value: str) -> str:
    if value == "unknown":
        return "unknown"
    return f"reported_{value}_unverified"


def evaluate_vehicle_compatibility(profile: dict[str, Any]) -> dict[str, Any]:
    """Assess a declared vehicle profile without claiming verified installability.

    A make/model match is insufficient. Exact head-unit identity, model year,
    region, OS and firmware are required before platform declarations are assessed.
    All capability values remain unverified until checked against authoritative
    manufacturer/platform evidence and a controlled field test.
    """
    if not isinstance(profile, dict):
        raise TypeError("profile must be an object")

    identity: dict[str, Any] = {}
    missing: list[str] = []
    for field in _REQUIRED_IDENTITY_TEXT:
        value = profile.get(field)
        if not isinstance(value, str) or not value.strip():
            missing.append(field)
        else:
            identity[field] = value.strip()

    model_year = profile.get("model_year")
    if (
        isinstance(model_year, bool)
        or not isinstance(model_year, int)
        or not 1900 <= model_year <= 2100
    ):
        missing.append("model_year")
    else:
        identity["model_year"] = model_year

    if missing:
        return {
            "decision": "insufficient_identity",
            "vehicle_identity": identity,
            "missing_identity_fields": sorted(set(missing)),
            "platform_assessment": {},
            "evidence_status": "not_assessed",
            "evidence_refs_received": 0,
            "installability_confirmed": False,
            "recommendation": "phone_first",
            "warnings": [
                "Vehicle make/model alone does not establish head-unit compatibility.",
                "Supply the exact regional head-unit model, part number, OS and firmware.",
            ],
            "safety": {
                "can_bus_write": False,
                "obd_write": False,
                "autonomous_vehicle_control": False,
            },
        }

    capabilities: dict[str, str] = {}
    for field in _CAPABILITY_FIELDS:
        value = profile.get(field, "unknown")
        if not isinstance(value, str) or value not in _ALLOWED_SUPPORT:
            raise ValueError(f"{field} must be supported, unsupported or unknown")
        capabilities[field] = value

    connections: dict[str, str] = {}
    for field in _CONNECTION_FIELDS:
        value = profile.get(field, "unknown")
        if not isinstance(value, str) or value not in _ALLOWED_CONNECTION:
            raise ValueError(
                f"{field} must be wired, wireless, both, unsupported or unknown"
            )
        connections[field] = value

    evidence_refs = profile.get("evidence_refs", [])
    if (
        not isinstance(evidence_refs, list)
        or len(evidence_refs) > 10
        or any(not isinstance(item, str) or not item.strip() for item in evidence_refs)
    ):
        raise ValueError("evidence_refs must contain at most 10 non-empty strings")

    warnings: list[str] = [
        "Capability declarations and evidence references are operator-supplied and unverified.",
        "Installability requires current manufacturer/platform documentation and a field test.",
    ]
    usb = capabilities["usb_data_support"]
    if usb == "unsupported":
        for platform, mode in connections.items():
            if mode in {"wired", "both"}:
                warnings.append(
                    f"{platform}_conflict: wired projection is declared but USB data is unsupported"
                )

    if (
        capabilities["android_automotive_os_support"] == "supported"
        and "android automotive" not in identity["head_unit_os"].lower()
    ):
        warnings.append(
            "android_automotive_os_conflict: head-unit OS does not identify Android Automotive OS"
        )

    platform_assessment = {
        "android_auto": {
            "status": _reported_status(capabilities["android_auto_support"]),
            "declared_connection": connections["android_auto_connection"],
        },
        "android_automotive_os": {
            "status": _reported_status(capabilities["android_automotive_os_support"]),
            "head_unit_os_identifies_aaos": (
                "android automotive" in identity["head_unit_os"].lower()
            ),
        },
        "carplay": {
            "status": _reported_status(capabilities["carplay_support"]),
            "declared_connection": connections["carplay_connection"],
        },
    }

    platform_support = (
        capabilities["android_auto_support"],
        capabilities["android_automotive_os_support"],
        capabilities["carplay_support"],
    )
    if "supported" in platform_support:
        decision = "candidate_only_unverified"
    elif all(value == "unsupported" for value in platform_support):
        decision = "reported_no_supported_platform_unverified"
    else:
        decision = "identified_capabilities_unknown"

    return {
        "decision": decision,
        "vehicle_identity": identity,
        "platform_assessment": platform_assessment,
        "declared_capabilities": capabilities,
        "declared_connections": connections,
        "evidence_status": (
            "operator_supplied_unverified" if evidence_refs else "none_supplied"
        ),
        "evidence_refs_received": len(evidence_refs),
        "installability_confirmed": False,
        "recommendation": "phone_first",
        "warnings": warnings,
        "safety": {
            "can_bus_write": False,
            "obd_write": False,
            "autonomous_vehicle_control": False,
        },
    }
