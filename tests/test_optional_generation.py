"""Optional model tests without downloading weights or reading final questions."""
from unittest.mock import patch

from src.app.optional_generation import optional_grounded_answer

CITED = {
    "question": "When is the deadline to submit the final thesis?",
    "refused": False,
    "status": "source_extract",
    "answer": "Students must submit the thesis at least 5 working days before defence.",
    "citation": {
        "document_id": "DOC-EX",
        "passage_id": "EX-1",
        "page_section": "Final Thesis",
        "source_url": "https://example.org/studies",
    },
}

def test_refusal_is_preserved():
    refused = {"refused": True, "answer": "", "citation": None,
               "status": "insufficient_evidence"}
    with patch("src.app.optional_generation.extractive_answer", return_value=refused):
        result = optional_grounded_answer("Can I bring pets into a dorm?",
                                          generator=lambda *args, **kwargs: None)
    assert result["refused"]
    assert not result["optional_generation"]["used"]

def test_optional_paraphrase_does_not_change_baseline_answer_or_citation():
    fake = lambda prompt, **kwargs: [{"generated_text":
        "Submit the thesis at least 5 working days before defence."}]
    with patch("src.app.optional_generation.extractive_answer", return_value=CITED):
        result = optional_grounded_answer(CITED["question"], generator=fake)
    assert result["answer"] == CITED["answer"]
    assert result["citation"] == CITED["citation"]
    assert result["optional_generation"]["used"]
    assert "5" in result["optional_generated_text"]

def test_unbacked_number_is_rejected():
    fake = lambda prompt, **kwargs: [{"generated_text":
        "Submit the thesis 14 days before defence."}]
    with patch("src.app.optional_generation.extractive_answer", return_value=CITED):
        result = optional_grounded_answer(CITED["question"], generator=fake)
    assert "optional_generated_text" not in result
    assert not result["optional_generation"]["used"]
