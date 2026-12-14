from app.services.java_runtime import java_runtime_status
def test_java_status_contract():
    result=java_runtime_status()
    assert "available" in result and result["required"] is False
