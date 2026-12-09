"""Isolated API and interface checks using illustrative evidence only."""
from fastapi.testclient import TestClient

from src.app.api import app
from src.app.frontend import answer_ui

client = TestClient(app)


def test_health():
    assert client.get("/health").json()["status"] == "ok"


def test_live_refuses_unconnected_models():
    response = client.post("/ask", json={"question": "When are exam appeals due?"})
    assert response.status_code == 200
    data = response.json()
    assert data["refused"] is True
    assert data["status"] == "not_connected"


def test_illustrative_answer_retains_citation():
    response = client.post("/ask", json={
        "question": "When does the library desk close on Fridays?",
        "mode": "demo",
    })
    assert response.status_code == 200
    data = response.json()
    assert data["answer"] == "The library desk closes at 18:00 on Fridays."
    assert data["citation"]["passage_id"] == "DEMO-001"
    assert data["mode"] == "demo"
    assert data["passages"][0]["document_id"] == "DEMO-POLICY"


def test_illustrative_question_without_support_is_refused():
    response = client.post("/ask", json={
        "question": "Does the university pay for groceries?",
        "mode": "demo",
    })
    assert response.status_code == 200
    assert response.json()["refused"] is True


def test_api_rejects_empty_question():
    assert client.post("/ask", json={"question": ""}).status_code == 422


def test_ui_escapes_question_and_shows_mode():
    response, evidence, metadata = answer_ui(
        "When does the library desk close on Fridays?", "demo"
    )
    assert "18:00" in response
    assert "<mark>" in evidence
    assert "illustrative_demo" in metadata
