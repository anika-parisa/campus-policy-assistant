"""Regression tests for the integrated CPA API and evidence presentation.

The old 'demo mode' tests were replaced because CPA now uses actual team models.
"""
from fastapi.testclient import TestClient

from src.app.api import app
from src.app.frontend import answer_card, evidence_card, meta_card, build_app
from src.app.service import status

client = TestClient(app)


def test_health():
    response = client.get('/health')
    assert response.status_code == 200
    assert response.json()['status'] == 'ok'
    assert 'retrieval_assets' in response.json()
    assert 'classifier_assets' in response.json()


def test_api_rejects_empty_question():
    assert client.post('/ask', json={'question': ''}).status_code == 422


def test_actual_answer_payload_has_required_fields():
    response = client.post('/ask', json={'question': 'How can students apply for housing?'})
    assert response.status_code == 200
    obj = response.json()
    for key in ('question', 'answer', 'refused', 'citation', 'intent',
                'passages', 'status', 'evaluation_state'):
        assert key in obj
    if not obj['refused']:
        assert obj['citation'] is not None
        assert obj['highlight'] is not None
        assert obj['answer']


def test_refusal_card_says_evidence_is_insufficient():
    card = answer_card({'refused': True, 'refusal_message':
                        'No sufficiently supported source.', 'status': 'refused'})
    assert 'NO CONFIRMED POLICY ANSWER' in card
    assert 'No sufficiently supported source' in card


def test_display_escapes_untrusted_html():
    result = {'refused': True, 'refusal_message': '<script>alert(1)</script>',
              'status': 'refused'}
    out = answer_card(result)
    assert '<script>' not in out
    assert '&lt;script&gt;' in out


def test_interface_builds():
    assert build_app() is not None
