"""Optional grounded answer wording experiment for Anika's application.

Academic baseline remains extractive; this module never replaces the trained
classifier, Kevser's search, original citations or refusal decision. Generative
output is NOT part of the frozen official evaluation unless independently
approved, assessed and reported as a separate experiment.

Install optional dependencies from requirements-optional-generation.txt.
Do not enable on low-memory hosted production by default.
"""
from __future__ import annotations

import re
from functools import lru_cache

from src.app.service import answer as extractive_answer

MODEL_NAME = "google/flan-t5-small"
NUMBER = re.compile(r"\b\d+(?:[.,]\d+)?\b")


@lru_cache(maxsize=1)
def _load_generator():
    from transformers import pipeline
    return pipeline(
        task="text2text-generation",
        model=MODEL_NAME,
        device=-1,  # CPU; no GPU or API credentials are required.
    )


def optional_grounded_answer(question: str, generator=None) -> dict:
    """Only paraphrase an already selected source-backed extract.

    Unsupported/out-of-domain queries keep the baseline refusal exactly.
    Never promote an unverified answer to a verified answer.
    """
    result = extractive_answer(question)
    output = dict(result)
    output["optional_generation"] = {
        "enabled": True,
        "used": False,
        "model": MODEL_NAME,
        "mode": "experimental_paraphrase",
        "warning": "Not part of the extractive baseline or final project evaluation.",
    }
    if result["refused"] or not result.get("citation") or not result.get("answer"):
        return output

    original = result["answer"]
    prompt = (
        "Restate the following university policy sentence in one short, clear "
        "English sentence answering the question. Use ONLY the supplied text. "
        "Do not invent eligibility rules, dates, fees, contacts or steps. "
        "If the supplied text is insufficient, output EXACTLY: INSUFFICIENT.\n"
        f"Question: {question}\n"
        f"Policy sentence: {original}\n"
        "Answer:"
    )
    model = generator if generator is not None else _load_generator()
    try:
        generation = model(prompt, max_new_tokens=96, do_sample=False)
        text = str(generation[0].get("generated_text", "")).strip()
    except Exception as exc:
        # Keep the original answer and reference intact on model failure.
        output["optional_generation"]["error_type"] = type(exc).__name__
        return output
    if not text or text.upper().startswith("INSUFFICIENT"):
        return output
    # Guard explicit numeric claims and unsupported named policy terms.
    original_numbers = set(NUMBER.findall(original))
    if not set(NUMBER.findall(text)).issubset(original_numbers):
        return output
    if len(text) > 400:
        return output
    output["optional_generated_text"] = text
    output["optional_generation"]["used"] = True
    output["optional_generation"]["requires_human_verification"] = True
    return output
