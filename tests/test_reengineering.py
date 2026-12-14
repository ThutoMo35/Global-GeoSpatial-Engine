from app.services.reengineering import cycle_blueprint

def test_cycle_is_ordered_and_has_human_approval_gate():
 out=cycle_blueprint()
 assert out["sequence"][0]=="inspect"
 assert out["sequence"][-1]=="release_rollback"
 assert "approval" in out["sequence"]
 assert len(out["required_artifacts"])>=5

def test_cycle_has_nonnegotiable_evidence_invariants():
 invariants=cycle_blueprint()["invariants"]
 assert any("skipped tests" in x for x in invariants)
 assert any("explicit approval" in x for x in invariants)
