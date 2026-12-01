from src.app.service import ask

def test_starter_refuses_without_models():
    result = ask("Sample smoke-test input")
    assert result["refused"] is True
    assert result["mode"] == "starter"
    assert result["passages"] == []
