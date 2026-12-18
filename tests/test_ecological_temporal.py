from app.services.ecological_research import biodiversity_indices,feasibility_assessment,ecological_process_catalogue
from app.services.temporal_layers import ingest_features,query_features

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
