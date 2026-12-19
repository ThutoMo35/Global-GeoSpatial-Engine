from app.core.stabilizer import runtime_diagnostics


def test_runtime_diagnostics_returns_stable_schema():
    result = runtime_diagnostics()
    assert result["status"] in {"ok", "degraded"}
    assert isinstance(result["ready"], bool)
    assert isinstance(result["errors"], list)
    assert isinstance(result["warnings"], list)
    assert "catalogue_json_integrity" in result["checks"]


def test_runtime_diagnostics_does_not_claim_external_services_are_checked():
    result = runtime_diagnostics()
    assert "external providers" in result["notice"]
