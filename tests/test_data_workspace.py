from app.services.data_workspace import ingest_records, compare_periods

def test_ingestion_is_idempotent_and_preserves_conflicts(tmp_path,monkeypatch):
    monkeypatch.setenv("GGE_DATA_LEDGER_DB",str(tmp_path/"ledger.sqlite"))
    a={"id":"station-1","observed_at":"2026-01-01T00:00:00Z","rain_mm":10}
    first=ingest_records("rainfall","sensor-a",[a])
    second=ingest_records("rainfall","sensor-a",[a])
    third=ingest_records("rainfall","sensor-b",[a])
    assert first["inserted"]==1
    assert second["duplicates"]==1
    assert third["inserted"]==1

def test_period_comparison(tmp_path,monkeypatch):
    monkeypatch.setenv("GGE_DATA_LEDGER_DB",str(tmp_path/"ledger.sqlite"))
    ingest_records("rainfall","sensor-a",[
      {"id":"a","observed_at":"2025-01-01T00:00:00Z","rain_mm":10},
      {"id":"b","observed_at":"2026-01-01T00:00:00Z","rain_mm":20}])
    result=compare_periods("rainfall","2026-01-01T00:00:00Z","2026-12-31T23:59:59Z",
      "2025-01-01T00:00:00Z","2025-12-31T23:59:59Z")
    assert result["mean_comparison"]["rain_mm"]["absolute_change"]==10
