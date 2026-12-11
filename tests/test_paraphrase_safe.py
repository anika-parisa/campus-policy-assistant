"""Synthetic-only paraphrase regression tests.

No held-out questions or gold answers are imported. These fixtures protect
against returning plausible but unrelated policy claims.
"""
from src.app import service
from src.app.paraphrase import concept_terms, search_variants
from src.common import Hit, Passage


class Lookup:
    def __init__(self, original=(), expanded=()):
        self.original = list(original)
        self.expanded = list(expanded)
        self.queries = []

    def search(self, question, k=5):
        self.queries.append(question)
        return (self.original if len(self.queries) == 1 else self.expanded)[:k]


def hit(text, score=25.0):
    return Hit(Passage("EX-001", "DOC-SYN", "https://example.org/housing",
                       "Housing regulations", text), score)


def test_common_short_suggestions_and_varied_lengths():
    examples = service.sample_questions()
    assert len(examples) >= 10
    lengths = [len(item.split()) for item in examples]
    assert min(lengths) <= 3
    assert max(lengths) >= 11
    assert all("Answer example (development)" not in x for x in examples)


def test_short_policy_question_not_rejected_as_off_topic():
    assert service._question_domain("Dorm fees?") == "policy"
    assert service._question_domain("Resit exams?") == "policy"


def test_synonym_expansion_preserves_original_first():
    qs = search_variants("How much does a dorm room cost?")
    assert qs[0] == "How much does a dorm room cost?"
    assert len(qs) == 2
    assert "dormitory" in qs[1]
    assert "price" in qs[1]


def test_synonyms_make_equivalent_exam_terminology():
    assert "retake" in concept_terms("resit exam")
    assert "retake" in concept_terms("retake examination")
    extracted = service.choose_sentence(
        "Can I resit an exam?",
        "Students may retake their examination after registration."
    )
    assert extracted is not None
    assert "retake" in extracted["text"]


def test_expanded_result_can_answer_numeric_question_with_source_offset(monkeypatch):
    passage = "General information. The dormitory room price is 150 EUR per month."
    lookup = Lookup(original=[], expanded=[hit(passage, score=27)])
    monkeypatch.setattr(service, "_retriever", lambda: lookup)
    monkeypatch.setattr(service, "_refusal_config", lambda: None)
    result = service.answer("How much does a dorm room cost?")
    assert len(lookup.queries) == 2
    assert not result["refused"]
    assert "150 EUR" in result["answer"]
    assert result["citation"]["document_id"] == "DOC-SYN"
    assert result["answer"] == passage[
        result["highlight"]["start"]:result["highlight"]["end"]
    ]


def test_no_number_means_no_price_answer(monkeypatch):
    lookup = Lookup(original=[hit("University dormitory housing fees apply to all residents.", 50)])
    monkeypatch.setattr(service, "_retriever", lambda: lookup)
    result = service.answer("How much do dorm rooms cost?")
    assert result["refused"]
    assert result["answer"] == ""


def test_out_of_scope_not_satisfied_by_expansion(monkeypatch):
    def no_retriever():
        raise AssertionError("Off-topic queries must never invoke retrieval.")
    monkeypatch.setattr(service, "_retriever", no_retriever)
    response = service.answer("Who won the football match?")
    assert response["refused"]
    assert response["status"] == "out_of_scope"


def test_related_but_unrelated_policy_sentence_is_refused(monkeypatch):
    lookup = Lookup(
        original=[],
        expanded=[hit("Architecture students design environmental buildings.", 100)]
    )
    monkeypatch.setattr(service, "_retriever", lambda: lookup)
    result = service.answer("Can I retake a failed exam?")
    assert result["refused"]
    assert result["answer"] == ""


def test_paraphrased_grade_appeal(monkeypatch):
    passage = "Students may appeal grades within five working days."
    monkeypatch.setattr(service, "_retriever", lambda: Lookup(original=[hit(passage)]))
    result = service.answer("What should I do if I disagree with my mark?")
    assert not result["refused"]
    assert result["answer"] == passage


def test_deposit_is_not_room_price(monkeypatch):
    passage = "The dormitory deposit is 150 EUR."
    monkeypatch.setattr(service, "_retriever", lambda: Lookup(original=[hit(passage)]))
    assert service.answer("Dormitory prices?")["refused"]
    monkeypatch.setattr(service, "_retriever", lambda: Lookup(original=[hit(passage)]))
    result = service.answer("How much is the accommodation deposit?")
    assert not result["refused"]
    assert result["answer"] == passage


def test_no_free_parking_inference(monkeypatch):
    passage = "Dormitory parking is available to students."
    monkeypatch.setattr(service, "_retriever", lambda: Lookup(original=[hit(passage)]))
    assert service.answer("Can I get free dormitory parking?")["refused"]


def test_numeric_value_not_inferred_from_section_number(monkeypatch):
    passage = "Section 12 describes the dormitory room price."
    monkeypatch.setattr(service, "_retriever", lambda: Lookup(original=[hit(passage)]))
    assert service.answer("How much does a dorm room cost?")["refused"]


def test_related_passages_display_source_links():
    from src.app.frontend import evidence_card
    result = {"passages": [{"text": "Related source text.", "passage_id": "p1",
                             "document_id": "D1", "rank": 1, "score": 2,
                             "page_section": "Housing", "source_url": "https://example.org/housing"}]}
    assert 'href="https://example.org/housing"' in evidence_card(result)
