import pytest
from app.services import system_governance as gov

def test_change_lifecycle_and_audit_chain(tmp_path,monkeypatch):
    monkeypatch.setenv("GGE_GOVERNANCE_DB",str(tmp_path/"gov.sqlite"))
    change=gov.create_change("Upgrade raster reader","Add validated reader","dependency","medium","operator","Restore pinned dependency lock.")
    assert change["status"]=="proposed"
    with pytest.raises(ValueError):gov.transition_change(change["change_id"],"implemented","operator")
    with pytest.raises(ValueError):gov.transition_change(change["change_id"],"approved","operator","operator")
    approved=gov.transition_change(change["change_id"],"approved","reviewer","independent-approver")
    assert approved["approved_by"]=="independent-approver"
    gov.transition_change(change["change_id"],"in_progress","operator")
    gov.transition_change(change["change_id"],"implemented","operator")
    verification=gov.verify_audit_chain()
    assert verification["valid"] is True
    assert verification["complete"] is True
    assert gov.list_events()["events"]

def test_audit_chain_detects_tampering(tmp_path,monkeypatch):
    monkeypatch.setenv("GGE_GOVERNANCE_DB",str(tmp_path/"gov.sqlite"))
    gov.record_event("operator","test.event","unit",{"safe":True})
    import sqlite3
    con=sqlite3.connect(tmp_path/"gov.sqlite")
    con.execute("UPDATE audit_events SET target='tampered'")
    con.commit();con.close()
    assert gov.verify_audit_chain()["valid"] is False

def test_blueprint_is_generated_from_app_routes():
    from fastapi import FastAPI
    app=FastAPI(version="test")
    @app.get("/sample")
    def sample():return {"ok":True}
    result=gov.system_blueprint(app)
    assert any(route["path"]=="/sample" for route in result["routes"])
    assert result["version"]=="test"
