"""Small, conservative vocabulary bridge for everyday student wording.

This is NOT a semantic entailment model. It only expands common paraphrases
for source retrieval and sentence overlap; the original policy text remains
the only permitted answer. No question labels or protected final cases are used.
"""
from __future__ import annotations

import re

# Keep topics distinct (e.g. tuition versus dorm fees, retake versus reschedule).
CONCEPTS = {
    "dormitory": ("dormitory", "dormitories", "dorm", "dorms", "accommodation", "housing", "lodging"),
    "retake": ("retake", "retakes", "retaking", "resit", "resits", "resitting", "repeat"),
    "examination": ("exam", "exams", "examination", "examinations", "test", "tests"),
    "tuition": ("tuition", "tuitionfee", "studyfee"),
    "price": ("price", "prices", "cost", "costs", "charge", "charges"),
    "scholarship": ("scholarship", "scholarships", "bursary", "bursaries", "grant", "grants"),
    "appeal": ("appeal", "appeals", "appealing", "contest"),
    "application": ("apply", "applying", "application", "applications", "applicant", "applicants"),
    "deadline": ("deadline", "deadlines", "due", "cutoff"),
    "remote": ("remote", "remotely", "online", "distance"),
    "grade": ("grade", "grades", "mark", "marks"),
    "transcript": ("transcript", "transcripts"),
    "payment": ("pay", "paying", "payment", "payments"),
    "credit": ("credit", "credits", "ects"),
    "exchange": ("exchange", "erasmus"),
    "diploma": ("diploma", "diplomas", "certificate", "certificates"),
}
_LOOKUP = {word: key for key, words in CONCEPTS.items() for word in words}
_WORDS = re.compile(r"[a-zA-Z0-9]+")


def concept_terms(text: str) -> set[str]:
    """Normalized content tokens; preserve tokens not in the small dictionary."""
    return {_LOOKUP.get(word, word) for word in _WORDS.findall(text.casefold())}


def search_variants(question: str) -> list[str]:
    """Original query first, then one conservative term-expanded query.

    The expanded query retrieves candidates only. It must not be interpreted
    as evidence that any returned passage answers the question.
    """
    raw = question.strip()
    if not raw:
        return []
    tokens = _WORDS.findall(raw.casefold())
    additions = []
    for token in tokens:
        concept = _LOOKUP.get(token)
        if not concept:
            continue
        for synonym in CONCEPTS[concept]:
            if synonym not in tokens and synonym not in additions:
                additions.append(synonym)
            if len(additions) >= 12:
                break
        if len(additions) >= 12:
            break
    return [raw, raw + " " + " ".join(additions)] if additions else [raw]


def topic_overlap(question: str, candidate: str, stop_terms: set[str]) -> float:
    q = concept_terms(question) - stop_terms
    if not q:
        return 0.0
    return len(q & (concept_terms(candidate) - stop_terms)) / len(q)
