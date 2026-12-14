"""Evidence-first response validation and abstention helpers."""
from dataclasses import asdict, dataclass
from math import isfinite
from typing import Iterable


@dataclass(frozen=True)
class Evidence:
    claim_id: str
    statement: str
    source_id: str
    source_uri: str | None = None
    source_version: str | None = None
    observed_at: str | None = None
    method: str | None = None
    confidence: float | None = None


def validate_evidence_record(record: Evidence) -> list[str]:
    errors = []
    if not record.claim_id.strip() or not record.statement.strip():
        errors.append("claim_id and statement are required")
    if not record.source_id.strip():
        errors.append("source_id is required")
    if record.confidence is not None and (
        not isinstance(record.confidence, (int, float))
        or not isfinite(record.confidence)
        or not 0 <= record.confidence <= 1
    ):
        errors.append("confidence must be finite and between 0 and 1")
    return errors


def assess_claims(claims: Iterable[str], evidence: Iterable[Evidence]) -> dict:
    """Only valid, linked records are surfaced; links do not prove factual truth."""
    by_claim: dict[str, list[Evidence]] = {}
    rejected_records = 0
    for item in evidence:
        if validate_evidence_record(item):
            rejected_records += 1
            continue
        by_claim.setdefault(item.claim_id, []).append(item)

    results = []
    for claim in claims:
        matches = by_claim.get(claim, [])
        results.append({
            "claim_id": claim,
            "status": "evidence_linked_requires_verification" if matches else "withheld_insufficient_evidence",
            "evidence": [asdict(x) for x in matches],
        })
    return {
        "claims": results,
        "withheld_count": sum(x["status"] == "withheld_insufficient_evidence" for x in results),
        "rejected_evidence_records": rejected_records,
        "guarantee": "Evidence links provide traceability only; they do not prove source truth or eliminate model errors.",
    }


def abstention_decision(*, evidence_sufficient: bool, source_current: bool,
                        contradictions_unresolved: bool, calibrated_confidence: float | None,
                        minimum_confidence: float = 0.75) -> dict:
    reasons = []
    if not evidence_sufficient:
        reasons.append("insufficient_evidence")
    if not source_current:
        reasons.append("source_freshness_unverified")
    if contradictions_unresolved:
        reasons.append("unresolved_source_conflict")
    if (calibrated_confidence is None or not isinstance(calibrated_confidence, (int, float))
            or not isfinite(calibrated_confidence) or not 0 <= calibrated_confidence <= 1):
        reasons.append("confidence_not_calibrated")
    elif calibrated_confidence < minimum_confidence:
        reasons.append("below_confidence_threshold")
    if not isinstance(minimum_confidence, (int, float)) or not isfinite(minimum_confidence) or not 0 <= minimum_confidence <= 1:
        reasons.append("invalid_confidence_threshold")
    return {"decision": "abstain" if reasons else "eligible_for_review",
            "reasons": reasons,
            "note": "Eligibility is not proof of correctness; high-impact outputs require human verification."}
