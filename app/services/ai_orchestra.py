"""Pluggable ensemble coordinator. Models never authorize access or execute actions."""
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class ModelSignal:
    model: str
    score: float
    rationale: str
    available: bool = True

    def __post_init__(self):
        if not 0.0 <= self.score <= 1.0:
            raise ValueError("Model scores must be between 0 and 1.")


class ModelAdapter(Protocol):
    name: str
    def predict(self, features: dict[str, float]) -> ModelSignal: ...


@dataclass(frozen=True)
class EnsembleDecision:
    risk_score: float
    signals: tuple[ModelSignal, ...]
    recommendation: str
    requires_human_review: bool


class AIOrchestra:
    def __init__(self, adapters: list[ModelAdapter] | None = None, review_threshold: float = 0.65):
        if not 0.0 < review_threshold <= 1.0:
            raise ValueError("review_threshold must be in (0, 1].")
        self.adapters = adapters or []
        self.review_threshold = review_threshold

    def evaluate(self, features: dict[str, float]) -> EnsembleDecision:
        signals = []
        for adapter in self.adapters:
            try:
                signal = adapter.predict(features)
                if signal.available:
                    signals.append(signal)
            except Exception:
                signals.append(ModelSignal(adapter.name, 1.0, "Model failure; manual review required."))
        if not signals:
            return EnsembleDecision(1.0, (), "Hold sensitive action; request review.", True)
        score = sum(s.score for s in signals) / len(signals)
        review = score >= self.review_threshold
        return EnsembleDecision(score, tuple(signals),
            "Hold and request review." if review else "Continue only under deterministic policy.", review)


class BackpropagationModelAdapter:
    name = "backpropagation-network"
    def __init__(self, predictor): self.predictor = predictor
    def predict(self, features):
        return ModelSignal(self.name, float(self.predictor(features)), "Backpropagation-trained model signal.")


class RandomForestModelAdapter:
    name = "random-forest"
    def __init__(self, predictor): self.predictor = predictor
    def predict(self, features):
        return ModelSignal(self.name, float(self.predictor(features)), "Random-forest model signal.")


class DecisionTreeLookaheadAdapter:
    name = "decision-tree-lookahead"
    def __init__(self, planner, max_depth=4):
        if not 1 <= max_depth <= 8: raise ValueError("Lookahead depth must be 1..8.")
        self.planner, self.max_depth = planner, max_depth
    def predict(self, features):
        return ModelSignal(self.name, float(self.planner(features, self.max_depth)),
                           f"Bounded lookahead depth={self.max_depth}.")
