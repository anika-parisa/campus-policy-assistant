"""Extractive-answer service connected to the agreed classifier/retriever interfaces.

Live mode remains guarded until trained components and a calibrated development
threshold are available. An isolated illustrative demo supports UI and API tests.
"""
from __future__ import annotations

import math
from typing import Any

from src.common import Hit, Passage
from src.app.answering import answer_from_hits

DISCLAIMER = "Not official advice. Verify important information in the cited university policy."
_DEMO_PASSAGE = Passage(
    passage_id="DEMO-001",
    document_id="DEMO-POLICY",
    source_url="https://example.org/illustrative-policy",
    page_section="Illustrative section 1",
    text=(
        "University library opening times can vary during holidays. "
        "The library desk closes at 18:00 on Fridays."
    ),
)


def _unavailable(message: str, mode: str, intent: Any = None) -> dict[str, Any]:
    return {
        "answer": "", "intent": intent, "passages": [], "refused": True,
        "refusal_message": message, "citation": None, "highlight": None,
        "retrieval_score": None, "disclaimer": DISCLAIMER,
        "mode": mode, "status": "not_connected" if mode == "live" else "refused",
    }


def _normalise_intent(value: Any) -> dict[str, Any] | None:
    if value is None:
        return None
    category = getattr(value, "category", None)
    if not isinstance(category, str):
        return None
    confidence = getattr(value, "confidence", None)
    return {
        "category": category,
        "confidence": float(confidence) if isinstance(confidence, (int, float))
        and math.isfinite(float(confidence)) else None,
    }


def ask(question: str, *, mode: str = "live", threshold: float | None = None) -> dict[str, Any]:
    """Routes a question to extractive answering without inventing policy evidence."""
    question = question.strip()
    if not question:
        raise ValueError("A non-empty student question is required.")
    if mode not in {"live", "demo"}:
        raise ValueError("Mode must be 'live' or 'demo'.")

    if mode == "demo":
        # The test fixture is not a university policy or a measured retrieval score.
        hits = [Hit(passage=_DEMO_PASSAGE, score=0.82)]
        result = answer_from_hits(question, hits, threshold=0.5)
        intent = {"category": "illustrative_demo", "confidence": None}
    else:
        try:
            from src.classification.inference import predict
            from src.retrieval.inference import search
            predicted = predict(question)
            hits = search(question, k=5)
        except (NotImplementedError, FileNotFoundError, ImportError) as exc:
            return _unavailable(
                "Trained classifier and retrieval indexes are not connected yet.",
                mode="live",
            )
        intent = _normalise_intent(predicted)
        if threshold is None:
            return _unavailable(
                "A refusal threshold has not yet been calibrated on retrieval tuning data.",
                mode="live", intent=intent,
            )
        result = answer_from_hits(question, hits, threshold=threshold)

    passages = [
        {
            "passage_id": hit.passage.passage_id,
            "document_id": hit.passage.document_id,
            "source_url": hit.passage.source_url,
            "page_section": hit.passage.page_section,
            "text": hit.passage.text,
            "score": float(hit.score),
        }
        for hit in hits[:5]
        if hit.passage.text.strip() and math.isfinite(float(hit.score))
    ]
    return {
        **result,
        "intent": intent,
        "passages": passages,
        "disclaimer": DISCLAIMER,
        "mode": mode,
        "status": "refused" if result["refused"] else "answered",
    }
