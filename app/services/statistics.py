"""Statistical inference helpers; SciPy is required for hypothesis tests."""
from statistics import variance
import math


def cronbach_alpha(responses: list[list[float | None]]) -> dict:
    """Raw alpha on complete cases. Reverse-code negative items before calling."""
    if not responses or len(responses[0]) < 2:
        raise ValueError("At least two questionnaire items are required.")
    width = len(responses[0])
    if any(len(row) != width for row in responses):
        raise ValueError("All respondent rows must have equal item count.")
    complete = [[float(v) for v in row] for row in responses if all(v is not None for v in row)]
    if len(complete) < 2: raise ValueError("At least two complete respondent records required.")
    if any(not math.isfinite(v) for row in complete for v in row):
        raise ValueError("Responses must be finite.")
    columns = list(zip(*complete, strict=True))
    total_scores = [sum(row) for row in complete]
    total_var = variance(total_scores)
    if total_var == 0: raise ValueError("Total-score variance is zero; alpha undefined.")
    alpha = (width/(width-1)) * (1-sum(variance(col) for col in columns)/total_var)
    return {"cronbach_alpha": alpha, "items": width, "complete_respondents": len(complete),
            "excluded_incomplete": len(responses)-len(complete),
            "method": "raw_alpha_complete_case",
            "interpretation": "Alpha alone does not establish dimensionality or validity."}


def hypothesis_test(test: str, groups: list[list[float]], *, alternative: str = "two-sided") -> dict:
    try:
        from scipy import stats
    except ImportError as exc:
        raise RuntimeError("Install the GGE stats extra: pip install '.[stats]'") from exc
    if alternative not in {"two-sided", "less", "greater"}:
        raise ValueError("Invalid alternative.")
    cleaned = [[float(x) for x in group] for group in groups]
    if any(len(g) < 2 or any(not math.isfinite(x) for x in g) for g in cleaned):
        raise ValueError("Each group requires at least two finite observations.")
    if test == "welch_t" and len(cleaned) == 2:
        result, null = stats.ttest_ind(*cleaned, equal_var=False, alternative=alternative), "Population means are equal."
    elif test == "paired_t" and len(cleaned) == 2 and len(cleaned[0]) == len(cleaned[1]):
        result, null = stats.ttest_rel(*cleaned, alternative=alternative), "Mean paired difference is zero."
    elif test == "mann_whitney" and len(cleaned) == 2:
        result, null = stats.mannwhitneyu(*cleaned, alternative=alternative), "The two distributions are equal under test assumptions."
    elif test == "kruskal" and len(cleaned) >= 2:
        result, null = stats.kruskal(*cleaned, nan_policy="raise"), "All groups have the same underlying distribution."
    else:
        raise ValueError("Test name and number/group sizes do not match.")
    return {"test": test, "null_hypothesis": null, "alternative": alternative,
            "statistic": float(result.statistic), "p_value": float(result.pvalue),
            "alpha_level": 0.05, "reject_null_at_alpha": bool(result.pvalue < 0.05),
            "warning": "Statistical significance is not effect size, causality or practical importance."}
