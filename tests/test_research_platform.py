from fastapi.testclient import TestClient
from app.main import app


def test_research_api_mounts_and_catalogues():
    client=TestClient(app)
    assert client.get("/api/v1/research/algorithms").status_code==200
    providers=client.get("/api/v1/research/data-providers").json()
    assert providers["total"]>=10
    assert client.get("/api/v1/research/data-providers?domain=marine").json()["total"]>=3


def test_research_algorithm_endpoint_executes_registered_method():
    client=TestClient(app)
    response=client.post("/api/v1/research/algorithms/execute",json={
      "algorithm_id":"GGE-MATH-004","parameters":{"counts":[10,10,10]}
    })
    assert response.status_code==200,response.text
    assert response.json()["result"]["species_richness"]==3


def test_research_upload_quarantines_and_hashes_file(tmp_path,monkeypatch):
    import app.api.routes.research_uploads as uploads
    monkeypatch.setattr(uploads,"ROOT",tmp_path)
    client=TestClient(app)
    response=client.post("/api/v1/research/uploads",
      files={"file":("field-notes.csv",b"site,value\\nA,12\\n","text/csv")},
      data={"title":"Field notes","source":"Research team","licence":"CC BY 4.0"})
    assert response.status_code==200,response.text
    item=response.json()
    assert item["storage_status"]=="quarantined_original"
    assert item["rights_status"]=="user_declared_unverified"
    assert (tmp_path/f"{item['upload_id']}.csv").read_bytes()==b"site,value\\nA,12\\n"
    meta=client.get(f"/api/v1/research/uploads/{item['upload_id']}")
    assert meta.status_code==200
    assert meta.json()["sha256"]==item["sha256"]


def test_research_upload_rejects_executable(tmp_path,monkeypatch):
    import app.api.routes.research_uploads as uploads
    monkeypatch.setattr(uploads,"ROOT",tmp_path)
    response=TestClient(app).post("/api/v1/research/uploads",
      files={"file":("payload.py",b"print(1)","text/plain")})
    assert response.status_code==415



def test_vehicle_compatibility_api_does_not_infer_from_make_and_model():
    response = TestClient(app).post(
        "/api/v1/devices/compatibility/evaluate",
        json={"make": "Honda", "model": "Fit", "model_year": 2018},
    )
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["decision"] == "insufficient_identity"
    assert result["installability_confirmed"] is False
    assert result["recommendation"] == "phone_first"
