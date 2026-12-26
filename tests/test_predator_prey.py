import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.ecological_research import biodiversity_indices, feasibility_assessment, ecological_process_catalogue
from app.services.predator_prey import simulate_predator_prey
from app.services.temporal_layers import ingest_features, query_features


def test_biodiversity_indices():
 result=biodiversity_indices([10,10,0])
 assert result["species_richness"]==2
 assert 0<result["shannon_H"]<1

def test_feasibility_with_evidence_gaps():
 result=feasibility_assessment([
  {"name":"ecology","weight":2,"score":4,"evidence":"field baseline"},
  {"name":"water","weight":1,"score":None,"evidence":""}])
 assert result["decision"]=="insufficient_evidence"
 assert result["evidence_gaps"]==["water"]

def test_feasibility_is_evidence_qualified():
 result=feasibility_assessment([
  {"name":"ecology","weight":1,"score":4,"evidence":"survey"},
  {"name":"technical","weight":1,"score":4,"evidence":"engineering report"}])
 assert result["decision"]=="promising_subject_to_due_diligence"
 assert result["evidence_coverage"]==1

def test_temporal_layer_accepts_backfill_and_snapshot(tmp_path,monkeypatch):
 monkeypatch.setenv("GGE_SPATIAL_HISTORY_DB",str(tmp_path/"history.sqlite"))
 old={"type":"Feature","id":"site-1","geometry":{"type":"Point","coordinates":[25.9,-24.6]},"properties":{"observed_at":"2020-01-01T00:00:00Z","status":"old"}}
 new={"type":"Feature","id":"site-1","geometry":{"type":"Point","coordinates":[25.9,-24.6]},"properties":{"observed_at":"2026-01-01T00:00:00Z","status":"new"}}
 assert ingest_features("wetlands",[old],"legacy")["inserted"]==1
 assert ingest_features("wetlands",[new],"sensor")["inserted"]==1
 assert query_features("wetlands",at="2022-01-01T00:00:00Z")["features"][0]["properties"]["status"]=="old"
 assert query_features("wetlands",at="2026-12-01T00:00:00Z")["features"][0]["properties"]["status"]=="new"

def test_ecological_catalogue_domains():
 assert "biodiversity" in [x["id"] for x in ecological_process_catalogue()["domains"]]

def test_classical_predator_prey_returns_bounded_series():
 result=simulate_predator_prey(model="classical",initial_prey=40,initial_predators=9,
  duration=4,time_step=0.1,prey_growth_rate=0.8,attack_rate=0.04,
  predator_mortality=0.3,conversion_efficiency=0.02)
 assert result["steps"]==40
 assert len(result["series"])==41
 assert result["series"][0]["prey"]==40
 assert result["final"]["prey"]>=0 and result["final"]["predators"]>=0
 assert result["integration_method"]=="classical_fourth_order_Runge_Kutta"

def test_logistic_holling_ii_requires_capacity_and_simulates():
 result=simulate_predator_prey(model="logistic_holling_ii",initial_prey=40,initial_predators=9,
  duration=2,time_step=0.05,prey_growth_rate=0.8,attack_rate=0.04,
  predator_mortality=0.3,conversion_efficiency=0.02,carrying_capacity=100,handling_time=0.2)
 assert result["model"]=="logistic_holling_ii"
 assert all(p["prey"]>=0 and p["predators"]>=0 for p in result["series"])

def test_predator_prey_rejects_excessive_steps():
 with pytest.raises(ValueError,match="5000"):
  simulate_predator_prey(model="classical",initial_prey=10,initial_predators=2,
   duration=100,time_step=0.001,prey_growth_rate=0.5,attack_rate=0.02,
   predator_mortality=0.2,conversion_efficiency=0.1)

def test_predator_prey_rejects_negative_population_step():
 with pytest.raises(ValueError,match="negative population"):
  simulate_predator_prey(model="classical",initial_prey=1,initial_predators=100,
   duration=1,time_step=1,prey_growth_rate=0.5,attack_rate=10,
   predator_mortality=0.2,conversion_efficiency=0.1)

def test_predator_prey_api_endpoint():
 client=TestClient(app)
 response=client.post("/api/v1/ecology/predator-prey/simulate",json={
  "model":"logistic_holling_ii","initial_prey":40,"initial_predators":9,
  "duration":1,"time_step":0.1,"prey_growth_rate":0.8,"attack_rate":0.04,
  "predator_mortality":0.3,"conversion_efficiency":0.02,"carrying_capacity":100,
  "handling_time":0.2})
 assert response.status_code==200
 assert response.json()["model"]=="logistic_holling_ii"

def test_predator_prey_api_rejects_invalid_capacity():
 client=TestClient(app)
 response=client.post("/api/v1/ecology/predator-prey/simulate",json={
  "model":"logistic_holling_ii","initial_prey":40,"initial_predators":9,
  "duration":1,"time_step":0.1,"prey_growth_rate":0.8,"attack_rate":0.04,
  "predator_mortality":0.3,"conversion_efficiency":0.02})
 assert response.status_code==422
