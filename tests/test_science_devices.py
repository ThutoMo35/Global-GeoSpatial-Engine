import pytest

from app.services.science_processes import screen_observations,descriptive_summary,scientific_process_catalogue
from app.services.device_discovery import discover_local_devices,device_connection_policy

def sample():
 return [{"observed_at":"2026-12-14T10:00:00Z","variable":"water_level","value":2.1,"unit":"m","device_id":"logger-01","latitude":-24.65,"longitude":25.91},
 {"observed_at":"2026-12-14T11:00:00+00:00","variable":"water_level","value":2.3,"unit":"m","device_id":"logger-01","latitude":-24.65,"longitude":25.91}]

def test_observation_screening_and_summary():
 result=screen_observations(sample())
 assert result["accepted"]==2 and result["quarantined"]==0
 summary=descriptive_summary(sample())
 assert summary["groups"][0]["mean"]==2.2

def test_bad_observation_is_quarantined():
 row=sample()[0].copy(); row["latitude"]=200
 result=screen_observations([row])
 assert result["quarantined"]==1
 assert "invalid_latitude" in result["records"][0]["reasons"]

def test_duplicates_flagged_without_deletion():
 row=sample()[0]
 result=screen_observations([row,row])
 assert result["accepted"]==1 and result["quarantined"]==1

def test_device_discovery_is_passive():
 result=discover_local_devices()
 assert "devices" in result and "No network scanning" in result["safety"]
 assert device_connection_policy()["network_discovery"].startswith("disabled_by_default")

def test_process_catalogue_preserves_scientific_boundaries():
 result=scientific_process_catalogue()
 assert "qa_qc" in [x["id"] for x in result["processes"]]
 assert "preserve raw observations" in result["principles"]



from app.services.device_compatibility import evaluate_vehicle_compatibility


def _vehicle_profile(**overrides):
    profile = {
        "make": "Honda",
        "model": "Fit",
        "model_year": 2018,
        "region": "Southern Africa",
        "head_unit_manufacturer": "Example OEM",
        "head_unit_model": "HU-EXACT-01",
        "head_unit_part_number": "P/N-EXACT-01",
        "head_unit_os": "OEM embedded OS",
        "firmware": "1.0.0",
        "android_auto_support": "supported",
        "android_automotive_os_support": "unknown",
        "carplay_support": "unknown",
        "usb_data_support": "supported",
        "external_gnss_support": "unknown",
        "android_auto_connection": "wired",
        "carplay_connection": "unknown",
    }
    profile.update(overrides)
    return profile


def test_honda_fit_make_and_model_never_establish_installability():
    result = evaluate_vehicle_compatibility(
        {"make": "Honda", "model": "Fit", "model_year": 2018}
    )
    assert result["decision"] == "insufficient_identity"
    assert result["installability_confirmed"] is False
    assert result["recommendation"] == "phone_first"
    assert result["safety"]["can_bus_write"] is False


def test_exact_head_unit_profile_still_requires_authoritative_verification():
    result = evaluate_vehicle_compatibility(_vehicle_profile())
    assert result["decision"] == "candidate_only_unverified"
    assert result["platform_assessment"]["android_auto"]["status"] == (
        "reported_supported_unverified"
    )
    assert result["installability_confirmed"] is False


def test_wired_projection_conflict_is_reported_not_silently_accepted():
    result = evaluate_vehicle_compatibility(
        _vehicle_profile(usb_data_support="unsupported")
    )
    assert any("wired projection" in warning for warning in result["warnings"])
    assert result["installability_confirmed"] is False


def test_invalid_capability_values_are_rejected():
    with pytest.raises(ValueError):
        evaluate_vehicle_compatibility(
            _vehicle_profile(android_auto_support="probably")
        )
