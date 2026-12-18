import math
from app.services.evidence_guard import (
    Evidence, assess_claims, abstention_decision, validate_evidence_record,
)


def test_unsupported_claim_is_withheld():
    result = assess_claims(["claim-a"], [])
    assert result["claims"][0]["status"] == "withheld_insufficient_evidence"


def test_evidence_link_is_not_called_proof():
    evidence = Evidence(claim_id="claim-a", statement="rainfall measured",
                        source_id="station-17", confidence=0.9)
    result = assess_claims(["claim-a"], [evidence])
    assert result["claims"][0]["status"] == "evidence_linked_requires_verification"
    assert result["withheld_count"] == 0


def test_invalid_evidence_is_rejected():
    evidence = Evidence(claim_id="claim-a", statement="", source_id="", confidence=math.nan)
    assert len(validate_evidence_record(evidence)) == 3
    assert assess_claims(["claim-a"], [evidence])["rejected_evidence_records"] == 1


def test_abstention_on_unresolved_conflict():
    result = abstention_decision(evidence_sufficient=True, source_current=True,
        contradictions_unresolved=True, calibrated_confidence=0.99)
    assert result["decision"] == "abstain"


def test_invalid_threshold_abstains():
    result = abstention_decision(evidence_sufficient=True, source_current=True,
        contradictions_unresolved=False, calibrated_confidence=0.99, minimum_confidence=2)
    assert result["decision"] == "abstain"
