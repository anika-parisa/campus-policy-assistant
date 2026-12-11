"""Conservative English student vocabulary normalization.

Expansion is a retrieval aid, not evidence of answer correctness. All answers
must still be checked against verbatim policy passages. No question labels,
held-out answers or per-question overrides are used.
"""
from __future__ import annotations

import re

CONCEPTS = {
    "dormitory": ("dormitory", "dormitories", "dorm", "dorms", "accommodation", "housing", "lodging"),
    "retake": ("retake", "retakes", "retaking", "retaken", "resit", "resits", "resitting"),
    "examination": ("exam", "exams", "examination", "examinations", "test", "tests"),
    "tuition": ("tuition", "tuitionfee", "studyfee"),
    "price": ("price", "prices", "cost", "costs", "charge", "charges", "fee", "fees", "rates"),
    "scholarship": ("scholarship", "scholarships", "bursary", "bursaries"),
    "grant": ("grant", "grants", "allowance", "allowances"),
    "appeal": ("appeal", "appeals", "appealing", "contest", "challenge"),
    "application": ("apply", "applying", "application", "applications", "applicant", "applicants"),
    "deadline": ("deadline", "deadlines", "due", "cutoff"),
    "remote": ("remote", "remotely", "online", "distance"),
    "grade": ("grade", "grades", "mark", "marks"),
    "transcript": ("transcript", "transcripts"),
    "payment": ("pay", "paying", "paid", "payment", "payments"),
    "credit": ("credit", "credits", "ects"),
    "exchange": ("exchange", "erasmus", "mobility"),
    "diploma": ("diploma", "diplomas"),
    "certificate": ("certificate", "certificates", "certification"),
    "refund": ("refund", "refunds", "refunded", "reimbursement", "reimburse", "reimbursed"),
    "discount": ("discount", "discounts", "reduction", "reductions", "reduced", "reduce"),
    "registration": ("register", "registering", "registration", "enrolment", "enrollment", "enrol", "enroll"),
    "requirement": ("requirement", "requirements", "required", "criteria", "criterion", "conditions", "eligibility", "eligible"),
    "permit": ("permit", "permits", "trp"),
    "university": ("university", "universities", "uni"),
    "programme": ("programme", "programmes", "program", "programs"),
    "recognition": ("recognition", "recognise", "recognised", "recognize", "recognized", "recognizing"),
    "internship": ("internship", "internships", "placement", "placements", "traineeship", "traineeships"),
    "thesis": ("thesis", "dissertation", "theses"),
    "defence": ("defence", "defense", "defending", "defend"),
    "translation": ("translation", "translations", "translate", "translated", "translating"),
    "fail": ("fail", "fails", "failed", "failing"),
    "minimum": ("minimum", "lowest", "least"),
    "close": ("close", "closes", "closing"),
    "assignment": ("assignment", "assignments", "coursework", "paper", "papers"),
    "accept": ("accept", "accepts", "accepted", "accepting"),
    "deposit": ("deposit", "deposits"),
    "rent": ("rent", "rental", "renting"),
    "room": ("room", "rooms"),
    "admission": ("admission", "admissions"),
    "document": ("document", "documents", "documentation"),
}
_LOOKUP = {word: key for key, words in CONCEPTS.items() for word in words}
_WORDS = re.compile(r"[^\W_]+", re.UNICODE)

# Apply to BOTH the query and source text. Preserve constraints and negation.
_PHRASES = [
    (r"\b(?:take|sit|do|repeat)\s+(?:the\s+|my\s+|an?\s+)?(?:exam(?:ination)?|test)s?\s+again\b", "retake examination"),
    (r"\b(?:take|sit|do)\s+(?:it|them)\s+again\b", "retake"),
    (r"\brepeat\s+(?:an?\s+|the\s+)?(?:exam(?:ination)?|test)s?\b", "retake examination"),
    (r"\b(?:do|did)\s+not\s+pass\b|\b(?:don.t|didn.t)\s+pass\b", "fail"),
    (r"\b(?:student\s+)?(?:place|somewhere)\s+to\s+live\b|\bstudent\s+residence\b(?!\s+permit)", "dormitory"),
    (r"\b(?:get|getting|receive|receiving)\s+(?:my\s+|the\s+|university\s+|our\s+)*(?:money|payments?|fees?)\s+back\b", "refund"),
    (r"\bmoney\s+back\b", "refund"),
    (r"\bpay\s+less\b|\blower\s+(?:the\s+)?tuition\b", "discount tuition"),
    (r"\bstudy\s+fees?\b", "tuition price"),
    (r"\bacademic\s+record\b", "transcript"),
    (r"\btemporary\s+residence\s+permit\b|\btemporary\s+residence\s+card\b", "residence permit"),
    (r"\b(?:artificial intelligence|ai chatbot|chatbot|chatgpt)\b", "ai"),
    (r"\b(?:entrance|entry)\s+(?:requirements?|criteria)\b", "admission requirement"),
    (r"\bhow\s+expensive\b", "how much price"),
    (r"\b(?:disagree\s+with|unhappy\s+with|challenge|contest)\s+(?:my\s+|the\s+|an?\s+)?(?:exam\s+)?(?:grade|mark|result)s?\b", "appeal grade"),
    (r"\b(?:taking|sitting|doing)\s+(?:it|them|the exam|my exam)\s+again\b", "retake"),
    (r"\b(?:tuition|study)\s+(?:payments?|fees?)\s+back\b", "tuition refund"),
    (r"\b(?:pay|paying)\s+(?:a\s+)?(?:lower|less)\s+tuition\b", "tuition discount"),
]

# Only query filler; not used to delete words from returned source text.
FILLER = set("""a an and are as at be been being by can could do does did for from
how i if in is it its of on or the this that those these to was were what when
where which who will would with you your my there me us our their they them he
she please tell know want wondering wonder need get getting really just actually
kindly possible possibility about regarding information question help much many
some any also ve ll m re s t d ve have has had make going someone something
university student students vilnius tech rule rules policy policies advice explain
find give guide wondering steps process procedure tell would really happen happens
""".split())


def normalized_text(text: str) -> str:
    result = str(text or "").casefold().replace("’", "'")
    for pattern, replacement in _PHRASES:
        result = re.sub(pattern, replacement, result)
    return result


def concept_terms(text: str) -> set[str]:
    return {_LOOKUP.get(word, word) for word in _WORDS.findall(normalized_text(text))}


def search_variants(question: str) -> list[str]:
    """Original plus a compact, balanced, concept-expanded query.

    Include each concept before extra synonyms so a long dormitory vocabulary
    list cannot crowd out price, application or other question constraints.
    """
    raw = question.strip()
    if not raw:
        return []
    tokens = _WORDS.findall(normalized_text(raw))
    keywords = list(dict.fromkeys(_LOOKUP.get(t, t) for t in tokens if t not in FILLER))
    synonyms = []
    for key in keywords:
        if key in CONCEPTS:
            synonyms.extend(word for word in CONCEPTS[key][:3] if word not in keywords)
    compact = " ".join(dict.fromkeys(keywords + synonyms[:18]))
    if compact and compact.casefold() != raw.casefold():
        return [raw, compact]
    return [raw]


def topic_overlap(question: str, candidate: str, stop_terms: set[str]) -> float:
    q = concept_terms(question) - stop_terms
    return len(q & (concept_terms(candidate) - stop_terms)) / len(q) if q else 0.0
