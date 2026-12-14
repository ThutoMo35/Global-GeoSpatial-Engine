from app.services.ai_orchestra import AIOrchestra, ModelSignal
from app.services.failsafe import FailSafeController, SystemMode
from app.services.vector_security import cosine_similarity, security_signal


class StubModel:
    name = "stub"
    def predict(self, features):
        return ModelSignal(self.name, 0.8, "test")


def test_orchestra_flags_review():
    result = AIOrchestra([StubModel()]).evaluate({"x": 1.0})
    assert result.requires_human_review
    assert result.risk_score == 0.8


def test_empty_orchestra_holds_sensitive_work():
    result = AIOrchestra().evaluate({})
    assert result.requires_human_review
    assert result.risk_score == 1.0


def test_failsafe_read_only_blocks_mutations():
    guard = FailSafeController()
    guard.trip(SystemMode.READ_ONLY, "test")
    assert guard.permits("read")
    assert not guard.permits("delete")
    assert not guard.recover(operator_approved=False, health_checks_passed=True)


def test_vector_novelty():
    assert cosine_similarity([1, 0], [1, 0]) == 1.0
    result = security_signal([0, 1], [[1, 0]])
    assert result["flag_for_review"]
