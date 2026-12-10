from fastapi.testclient import TestClient
from src.app.api import app
from src.app.service import choose_sentence, sample_questions, status
from src.app.frontend import build_app, answer_card, evidence_card

client = TestClient(app)

def test_api_validation():
    assert client.post('/ask',json={'question':''}).status_code == 422
    assert client.get('/health').json()['status'] == 'ok'

def test_verbatim_offsets():
    txt='This is an introduction. The library desk closes at 18:00 on Fridays.'
    chosen = choose_sentence('When does the library desk close on Fridays?',txt)
    assert chosen['text'] == txt[chosen['start']:chosen['end']]

def test_source_and_interface():
    assert len(sample_questions()) > 0
    assert build_app() is not None
    response={'refused':True,'refusal_message':'No passage','status':'refused'}
    assert 'No passage' in answer_card(response)
    assert 'No source passages' in evidence_card({'passages':[]})