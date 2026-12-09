"""I select extractive answers from retrieved policy passages and retain source provenance.

I keep refusal calibration separate from sentence extraction because retrieval-score
scales depend on the index and must be tuned on development data, not final tests.
"""
from __future__ import annotations

import math
import re
from collections.abc import Sequence
from typing import Any

from src.common import Hit

_STOP = {
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "could", "do",
    "does", "for", "from", "have", "how", "i", "in", "is", "it", "me", "my",
    "of", "on", "or", "should", "that", "the", "their", "there", "they",
    "this", "to", "was", "what", "when", "where", "which", "who", "will",
    "with", "would", "you", "your",
}
_WORD_RE = re.compile(r"[a-zA-Z0-9]+(?:['’][a-zA-Z]+)?")
_SENTENCE_RE = re.compile(r"[^.!?\n]+(?:[.!?]+|(?=\n)|$)", re.MULTILINE)


def _terms(text: str) -> set[str]:
    return {word for word in _WORD_RE.findall(text.casefold()) if word not in _STOP}


def _sentences(text: str) -> list[tuple[int, int, str]]:
    """I keep character offsets aligned with the complete original passage."""
    candidates: list[tuple[int, int, str]] = []
    for match in _SENTENCE_RE.finditer(text):
        raw = match.group()
        if not raw.strip():
            continue
        left = len(raw) - len(raw.lstrip())
        right = len(raw.rstrip())
        start, end = match.start() + left, match.start() + right
        if start < end:
            candidates.append((start, end, text[start:end]))
    return candidates


def _lexical_support(question: str, sentence: str) -> float:
    query = _terms(question)
    if not query:
        return 0.0
    evidence = _terms(sentence)
    common = query & evidence
    coverage = len(common) / len(query)
    precision = len(common) / max(len(evidence), 1)
    return 0.80 * coverage + 0.20 * precision


def refuse(hits: Sequence[Hit], threshold: float) -> bool:
    """I abstain when evidence is absent or the strongest retrieval score is too low.

    I do not interpret a threshold as calibrated until development experiments
    have measured its false-answer and false-refusal trade-off.
    """
    if not math.isfinite(float(threshold)):
        raise ValueError("The retrieval threshold must be finite.")
    valid_scores = [
        float(hit.score) for hit in hits
        if isinstance(hit.score, (int, float)) and math.isfinite(float(hit.score))
        and hit.passage.text.strip()
    ]
    return not valid_scores or max(valid_scores) < threshold


def extract_answer(question: str, hits: Sequence[Hit]) -> dict[str, Any]:
    """I return a verbatim evidence sentence with its document and passage offsets.

    This deterministic development baseline does not claim semantic entailment.
    The final system must use Kevser's retrieval scores and tuned refusal logic.
    """
    if not question or not question.strip():
        raise ValueError("The question must not be empty.")

    candidates: list[tuple[float, float, int, int, int, str, Hit]] = []
    for rank, hit in enumerate(hits):
        if not hit.passage.text.strip() or not math.isfinite(float(hit.score)):
            continue
        for start, end, sentence in _sentences(hit.passage.text):
            relevance = _lexical_support(question, sentence)
            query_terms = _terms(question)
            shared_terms = query_terms & _terms(sentence)
            if relevance <= 0 or len(shared_terms) < min(2, len(query_terms)):
                continue
            # I prioritize evidence wording and use result rank only to break ties.
            selection = relevance + 0.015 / (rank + 1)
            candidates.append((selection, relevance, -rank, start, end, sentence, hit))

    if not candidates:
        return {
            "answer": "", "supported_candidate": False, "citation": None,
            "highlight": None, "retrieval_score": None,
            "reason": "No sentence shares meaningful query terms.",
        }

    _, overlap, _, start, end, sentence, hit = max(
        candidates, key=lambda row: (row[0], row[1], row[2])
    )
    passage = hit.passage
    return {
        "answer": sentence,
        "supported_candidate": True,
        "citation": {
            "document_id": passage.document_id,
            "passage_id": passage.passage_id,
            "source_url": passage.source_url,
            "page_section": passage.page_section,
        },
        "highlight": {"start": start, "end": end, "text": sentence},
        "retrieval_score": float(hit.score),
        "lexical_overlap": round(overlap, 4),
        "reason": "Exact sentence extracted; semantic support requires review.",
    }


def answer_from_hits(
    question: str, hits: Sequence[Hit], threshold: float
) -> dict[str, Any]:
    """I combine score-based refusal with a cited, verbatim candidate answer."""
    if refuse(hits, threshold):
        return {
            "answer": "", "refused": True, "refusal_message":
            "I could not find sufficiently reliable supporting policy evidence.",
            "citation": None, "highlight": None,
            "disclaimer": "Not official advice. Check the original university policy.",
        }
    selection = extract_answer(question, hits)
    if not selection["supported_candidate"]:
        return {
            "answer": "", "refused": True, "refusal_message":
            "I could not locate a relevant sentence in the retrieved passages.",
            "citation": None, "highlight": None,
            "disclaimer": "Not official advice. Check the original university policy.",
        }
    return {
        **selection,
        "refused": False,
        "refusal_message": "",
        "disclaimer": "Not official advice. Check the original university policy.",
    }
