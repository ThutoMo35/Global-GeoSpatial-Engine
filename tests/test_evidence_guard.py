from app.services.evidence_guard import Evidence, assess_claims, abstention_decision


def test_unsupported_claim_is_withheld():
    result = assess_claims(["claim-a"], [])
    assert result["claims"][0]["status"] == "withheld_insufficient_evidence"


def test_evidence_link_is_recorded():
    evidence = Evidence(claim_id="claim-a", statement="rainfall measured",
                        source_id="station-17", confidence=0.9)
    result = assess_claims(["claim-a"], [evidence])
    assert result["withheld_count"] == 0


def test_abstention_on_unresolved_conflict():
    result = abstention_decision(evidence_sufficient=True, source_current=True,
        contradictions_unresolved=True, calibrated_confidence=0.99)
    assert result["decision"] == "abstain"
