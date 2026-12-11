"""Refusal and answer support checks on the actual service API.

Synthetic passages are fixtures only; this file does not use held-out test labels.
"""
from pathlib import Path
import json

from fastapi.testclient import TestClient

from src.app.api import app
from src.app import service
from src.common import Hit, Passage

client = TestClient(app)


class _Retriever:
    def __init__(self, hits):
        self.hits = hits

    def search(self, question, k=5):
        return self.hits[:k]


def _hit(text, score=12.0):
    return Hit(Passage("EX-001", "DOC-EX", "https://example.org/policy", "Section 1", text), score)


def test_refusal_if_retrieval_returns_nothing(monkeypatch):
    monkeypatch.setattr(service, "_retriever", lambda: _Retriever([]))
    result = service.answer("Is there a policy about exam rescheduling?")
    assert result["refused"]
    assert result["status"] == "no_retrieval"
    assert result["citation"] is None


def test_refusal_if_no_sentence_shares_question_terms(monkeypatch):
    monkeypatch.setattr(service, "_retriever", lambda: _Retriever([
        _hit("Annual archives are stored in the repository.", 0.1)
    ]))
    monkeypatch.setattr(service, "_refusal_config", lambda: None)
    result = service.answer("Can my pet receive a vaccination allowance?")
    assert result["refused"]
    assert not result["answer"]


def test_quoted_answer_and_highlight_offsets(monkeypatch):
    passage = "General introduction. The library desk closes at 18:00 on Fridays."
    monkeypatch.setattr(service, "_retriever", lambda: _Retriever([_hit(passage)]))
    monkeypatch.setattr(service, "_refusal_config", lambda: None)
    result = service.answer("When does the library desk close on Fridays?")
    assert not result["refused"]
    assert result["answer"] == passage[
        result["highlight"]["start"]:result["highlight"]["end"]
    ]
    assert result["citation"]["document_id"] == "DOC-EX"


def test_api_health_contains_tuning_readiness():
    response = client.get("/health")
    assert response.status_code == 200
    assert "refusal_tuning_available" in response.json()


def test_out_of_scope_question_does_not_search_policy_corpus(monkeypatch):
    def should_not_search():
        raise AssertionError("Off-topic query must not load the policy retriever")
    monkeypatch.setattr(service, "_retriever", should_not_search)
    result = service.answer("What is the weather tomorrow?")
    assert result["refused"]
    assert result["status"] == "out_of_scope"
    assert result["passages"] == []


def test_unrelated_passage_is_not_presented_as_an_answer(monkeypatch):
    monkeypatch.setattr(service, "_retriever", lambda: _Retriever([
        _hit("Architecture students draw perspective sketches of buildings.", 21.0)
    ]))
    result = service.answer("How do I apply for a university dormitory?")
    assert result["refused"]
    assert result["answer"] == ""
    assert result["citation"] is None
