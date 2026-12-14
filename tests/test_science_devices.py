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
