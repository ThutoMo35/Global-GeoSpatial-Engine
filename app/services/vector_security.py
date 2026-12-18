"""Privacy-conscious vector novelty helpers; not an authorization mechanism."""
from math import sqrt


def cosine_similarity(left: list[float], right: list[float]) -> float:
    if not left or len(left) != len(right):
        raise ValueError("Vectors must be non-empty and have equal dimensions.")
    dot = sum(a * b for a, b in zip(left, right, strict=True))
    nl, nr = sqrt(sum(a*a for a in left)), sqrt(sum(b*b for b in right))
    if nl == 0 or nr == 0: return 0.0
    return max(-1.0, min(1.0, dot / (nl * nr)))


def novelty_score(candidate: list[float], trusted_centroids: list[list[float]]) -> float:
    if not trusted_centroids: return 1.0
    return 1.0 - max(cosine_similarity(candidate, item) for item in trusted_centroids)


def security_signal(candidate: list[float], trusted_centroids: list[list[float]],
                    threshold: float = 0.35) -> dict[str, float | bool]:
    if not 0.0 <= threshold <= 1.0: raise ValueError("threshold must be between 0 and 1.")
    score = novelty_score(candidate, trusted_centroids)
    return {"novelty_score": score, "flag_for_review": score >= threshold}
