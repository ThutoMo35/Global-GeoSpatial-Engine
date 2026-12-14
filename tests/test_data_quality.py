import pytest
from app.services.data_quality import detect_outliers, classify_evidence_gap, validate_numeric_dataset
from app.services.statistics import cronbach_alpha


def test_mad_outlier_flags_extreme_value():
    flags = detect_outliers([10, 11, 10, 12, 11, 100], method="mad")
    assert any(flag.index == 5 for flag in flags)


def test_gap_classes():
    assert classify_evidence_gap(expected=True, observed=False, quality_known=False,
        evidence_available=False, interpretation_available=False) == "virgin"
    assert classify_evidence_gap(expected=True, observed=True, quality_known=False,
        evidence_available=True, interpretation_available=False) == "grey"


def test_validation_does_not_delete():
    result = validate_numeric_dataset([1, 2, "bad", 3])
    assert result["received"] == 4 and result["valid"] == 3
    assert result["rejected_indices"] == [2]
    assert result["automatic_deletion"] is False


def test_cronbach_alpha_complete_case():
    result = cronbach_alpha([[1,2,3],[2,3,4],[3,4,5],[4,5,6],[5,6,7]])
    assert result["items"] == 3
    assert result["complete_respondents"] == 5
    assert result["cronbach_alpha"] == pytest.approx(1.0)
