"""Integration service: retrieved policy evidence, a cautious answer, and explicit refusal.

Only document-backed text is presented. A final threshold must be selected on
retrieval tuning data and frozen before the held-out final evaluation.
"""
from __future__ import annotations

import csv
import json
import math
import os
import re
from functools import lru_cache
from pathlib import Path

from src.app.paraphrase import concept_terms, search_variants

DISCLAIMER = "Research prototype, not official university advice. Verify the original document."
STOP = set('a an and are as at be by can do does for from how i in is it of on or the this to was what when where which who will with you your my there me'.split())
ROOT = Path(__file__).resolve().parents[2]
WORD = re.compile(r"[a-zA-Z0-9]+")
SENTENCE = re.compile(r"[^.!?\n]+(?:[.!?]+|(?=\n)|$)", re.M)

# Search a wider set of BM25 passages before selecting evidence. The original
# top-five cutoff frequently missed the relevant university policy entirely.
EVIDENCE_SEARCH_K = 40
# Preserve the previous tuning rule as a fallback while testing new coverage.
# Only subject-matter policy questions are answered by this research prototype.
GENERIC = set("student students university vilnius tech policy policies information know need ask tell please can could would should what where when how do does is are there for from about study studies studying help".split())
ACADEMIC = set("admission admissions apply application applicant enrol enroll bachelor bachelors master masters degree course programme program semester exam exams grades grading grade appeal appeals academic credits ects thesis internship dissertation library libraries desk dormitory dormitories dorm housing accommodation room tuition scholarship scholarships fees fee discount payment residence permit visa immigration erasmus exchange mobility learning agreement partial student students university registration graduation diploma documents transcript assessment schedule lecturer faculty university study semester campus policy".split())
OFF_TOPIC = set("weather temperature forecast football soccer match recipe cooking dinner celebrity movie movies bitcoin stock price joke jokes song lyrics horoscope dating capital country president girlfriend boyfriend pizza traffic flights hotel restaurant".split())
GREETING = set("hi hello hey thanks thank you good morning good evening".split())

def _question_domain(question):
    raw = question.strip().lower()
    raw_words = set(WORD.findall(raw))
    if raw in GREETING or raw in {"hello!", "hi!", "hey!"}:
        return "greeting"
    if raw_words & OFF_TOPIC and not (raw_words & (ACADEMIC - {"university", "student", "students"})):
        return "out_of_scope"
    # Students often omit "university" from natural follow-up questions.
    # Let the retriever decide on unclear questions instead of rejecting them here.
    # Short questions such as "Dorm fees?" and "Retake exams?" are valid.
    if len(raw_words) >= 2 and (raw_words & ACADEMIC or
                                concept_terms(raw) & ACADEMIC):
        return "policy"
    if len(raw_words) >= 3:
        return "policy"
    return "out_of_scope"


def _focused_terms(text):
    return terms(text) - {(_stemmer().stem(x) if _stemmer() else x) for x in GENERIC}


# Broad academic subject names are not evidence of a specific policy.
TOPIC_TERMS = set(
    "admission admissions application international student students university "
    "college campus study studies academic semester examination exam exams grade "
    "grading dormitory dormitories dorm housing accommodation tuition fee fees "
    "scholarship visa residence permit policy rules programme program degree "
    "course credits learning exchange".split()
)
NON_ANCHORS = set("free new private summer live living give provide offer require requirement compulsory".split())


def _anchor_terms(question):
    stemmer = _stemmer()
    ignored = TOPIC_TERMS | NON_ANCHORS
    ignored = {stemmer.stem(t) if stemmer else t for t in ignored}
    return _focused_terms(question) - ignored


def _anchor_coverage(question, sentence):
    anchors = _anchor_terms(question)
    if not anchors:
        return 1.0
    return len(anchors & terms(sentence)) / len(anchors)


def _question_kind(question):
    q = question.lower().strip()
    if re.search(r"\b(when|deadline|date|how long)\b", q):
        return "when"
    if re.search(r"\b(how much|how many|number of|cost|price|fee|fees|amount)\b", q):
        return "quantity"
    if re.search(r"\b(how|steps|procedure|apply|register|submit)\b", q):
        return "procedure"
    if re.match(r"^(can|could|may|is|are|do|does|must|should|will)\b", q):
        return "yes_no"
    return "general"


def _sentence_usable(question, sentence):
    t = sentence["text"]
    if len(t) < 20 or len(t) > 550:
        return False
    if "http" in t and len(t) > 320:
        return False
    kind = _question_kind(question)
    if kind == "when":
        return bool(re.search(r"\b(\d{1,2}[:./-]\d{1,2}|20\d{2}|january|february|march|april|may|june|july|august|september|october|november|december|day|month|week|semester|deadline|before|after)\b", t.lower()))
    if kind == "quantity":
        # Merely mentioning a fee does not provide a fee amount.
        return bool(re.search(r"(?:\d|eur|€|free|no charge|waived|exempt)", t.lower()))
    if kind == "yes_no":
        # Do not infer permission/denial from a mere topic mention.
        return bool(re.search(
            r"\b(can|cannot|may|must|allowed|permitted|prohibited|required|"
            r"eligible|not|never|available|forbidden|non-refundable)\b",
            t.lower()
        ))
    return True



@lru_cache(maxsize=1)
def _stemmer():
    try:
        from nltk.stem.snowball import SnowballStemmer
        return SnowballStemmer("english")
    except ImportError:
        return None


def terms(text):
    stemmer = _stemmer()
    words = [t for t in concept_terms(text) if t not in STOP and len(t) > 1]
    return {stemmer.stem(t) if stemmer else t for t in words}


@lru_cache(maxsize=1)
def _document_titles():
    """Only public document metadata, never question labels or test answers."""
    result = {}
    for item in source_list():
        doc_id = item.get("document_id") or item.get("docID")
        if doc_id:
            result[doc_id] = item.get("title") or item.get("file") or ""
    return result


def _title_overlap(question, passage):
    title = _document_titles().get(passage.get("document_id"), "")
    qt, tt = terms(question), terms(title)
    if not qt or not tt:
        return 0.0
    return len(qt & tt) / len(qt)


def _related_source_message(passages):
    """Provide a useful route to evidence even when no claim can be verified."""
    if not passages:
        return "No passages were returned. Browse the original policy source library."
    return (
        "I found related university documents, but not a sufficiently supported "
        "sentence to answer this exact question. Review the source passages below "
        "or rephrase the question with a specific programme, fee, deadline, or policy."
    )


def choose_sentence(question, passage_text):
    """Returns a verbatim extract with character offsets; semantic proof is not implied."""
    q = terms(question)
    best = None
    for match in SENTENCE.finditer(passage_text):
        raw = match.group()
        stripped = raw.strip()
        if not stripped or len(stripped) < 12:
            continue
        if not _sentence_usable(question, {"text": stripped}):
            continue
        start = match.start() + len(raw) - len(raw.lstrip())
        end = start + len(stripped)
        shared = q & terms(stripped)
        if len(shared) < (1 if len(q) <= 2 else 2):
            continue
        score = len(shared) / max(len(q), 1)
        candidate = (score, -start, stripped, start, end)
        if best is None or candidate[:2] > best[:2]:
            best = candidate
    return None if best is None else dict(text=best[2], start=best[3], end=best[4], overlap=best[0])


def _intent(question):
    """Loads a real trained classifier when its saved artifacts are available."""
    try:
        from src.classification import inference
        out = inference.predict(question)
        if isinstance(out, dict):
            return {'category': str(out.get('category') or 'Unknown'), 'confidence': out.get('score')}
        return {'category': out.category, 'confidence': getattr(out, 'confidence', None)}
    except (ImportError, ModuleNotFoundError, FileNotFoundError, OSError, NotImplementedError, KeyError) as error:
        return {'category': 'Classifier awaiting saved model', 'confidence': None, 'detail': type(error).__name__}


@lru_cache(maxsize=1)
def _retriever():
    from src.retrieval.inference import Retrieval
    return Retrieval('fixed', 'stem', root=str(ROOT / 'models' / 'retrieval'))


@lru_cache(maxsize=1)
def _refusal_config():
    """Load development-calibrated settings; never infer thresholds from final data."""
    if os.environ.get('CAMPUS_REFUSAL_DISABLE_CONFIG') == '1':
        return None
    path = ROOT / 'models' / 'answering' / 'refusal_tuning.json'
    if path.exists():
        config = json.loads(path.read_text(encoding='utf-8'))
        if config.get('calibration_split') != 'retrieval_tuning':
            raise ValueError('Refusal thresholds must come from retrieval tuning data.')
        return config
    # Backward compatibility for explicit deployment overrides.
    raw = os.environ.get('CAMPUS_REFUSAL_THRESHOLD')
    if raw:
        return {'min_retrieval_score': float(raw), 'min_sentence_overlap': 0.0,
                'calibration_split': 'retrieval_tuning', 'method': 'legacy_environment'}
    return None


def status():
    model_dir = ROOT / 'models' / 'retrieval'
    retrieval_ready = all((model_dir / p).is_file()
                          for p in ['selected.json', 'fixed.csv', 'fixed_stem.pkl'])
    classifier_ready = (ROOT / 'models' / 'classifier' / 'tfidf' / 'model.joblib').exists()
    config = _refusal_config()
    return {'retrieval_assets': retrieval_ready, 'classifier_assets': classifier_ready,
            'refusal_threshold_frozen': False,
            'refusal_tuning_available': config is not None,
            'refusal_method': 'bm25_sentence_development_v4',
            'refusal_tuning_valid_for_current_rule': False}


def _retrieved_hits(question, k):
    """Retrieve original phrasing first, then a constrained synonym expansion."""
    retriever = _retriever()
    queries = search_variants(question)
    original = retriever.search(queries[0], k=max(k, EVIDENCE_SEARCH_K))
    merged = []
    seen = set()
    for query_index, hits in enumerate(
        [original] + [retriever.search(q, k=EVIDENCE_SEARCH_K // 2)
                      for q in queries[1:]]
    ):
        for hit in hits:
            key = (hit.passage.document_id, hit.passage.passage_id)
            if key not in seen:
                merged.append((hit, query_index))
                seen.add(key)
    return merged


def answer(question: str, k: int = 5) -> dict:
    question = (question or '').strip()
    if not question:
        raise ValueError('A question is required.')
    config = _refusal_config()
    domain = _question_domain(question)
    data = {'question': question, 'answer': '', 'refused': True, 'refusal_message': '',
            'citation': None, 'highlight': None, 'intent': _intent(question),
            'passages': [], 'disclaimer': DISCLAIMER,
            'status': 'unavailable', 'threshold': config,
            'evaluation_state': 'SOURCE-EXTRACT PROTOTYPE — manual semantic review required'}
    if domain != "policy":
        data["status"] = domain
        data["refusal_message"] = (
            "Hello! I can help with VILNIUS TECH admissions, exams, housing, "
            "fees and study policies. What would you like to know?"
            if domain == "greeting"
            else "This is a VILNIUS TECH policy assistant. That question is outside "
            "the university-document collection I can verify."
        )
        return data
    try:
        hits = _retrieved_hits(question, k)
    except (FileNotFoundError, ImportError, OSError, ModuleNotFoundError) as exc:
        data['refusal_message'] = f'Retrieval assets could not be loaded ({type(exc).__name__}).'
        return data
    passages = []
    options = []
    legacy_options = []
    core = _focused_terms(question)
    if not core:
        data["status"] = "insufficient_question"
        data["refusal_message"] = "Please specify the policy topic (for example, admissions, housing, exams, or tuition)."
        return data
    for rank, (hit, query_index) in enumerate(hits):
        p = hit.passage
        score = float(hit.score)
        if not math.isfinite(score) or score <= 0:
            continue
        passage = {
            "passage_id": p.passage_id,
            "document_id": p.document_id,
            "source_url": p.source_url,
            "page_section": p.page_section,
            "text": p.text,
            "score": round(score, 4),
            "rank": rank + 1,
            "query_variant": "original" if query_index == 0 else "vocabulary_expansion",
        }
        title_score = _title_overlap(question, passage)
        passage["title_overlap"] = round(title_score, 4)
        passages.append(passage)
        candidate = choose_sentence(question, p.text)
        if candidate is None or not _sentence_usable(question, candidate):
            continue
        sentence_words = terms(candidate["text"])
        passage_words = terms(p.text)
        core_in_sentence = len(core & sentence_words) / len(core)
        core_in_passage = len(core & passage_words) / len(core)
        candidate["core_overlap"] = core_in_sentence
        # A document can be relevant yet contain an unrelated sentence. Both
        # must match the specific question terms, not just common student words.
        relevance = (0.65 * core_in_sentence + 0.15 * core_in_passage
                     + 0.15 * title_score + 0.05 / (rank + 1))
        options.append((relevance, core_in_sentence, candidate, passage))
        if query_index == 0 and rank < 5:
            legacy_options.append((candidate["overlap"], -rank, core_in_sentence, candidate, passage))
    data["passages"] = sorted(
        passages, key=lambda x: (x["title_overlap"], x["score"]), reverse=True
    )[:max(5, k)]
    if not passages:
        data["status"] = "no_retrieval"
        data["refusal_message"] = "No matching university document was found for this question."
        return data
    if not options:
        data["status"] = "insufficient_evidence"
        data["refusal_message"] = "I couldn't locate a clear answer in the indexed university documents."
        return data
    _, core_overlap, candidate, evidence = max(options, key=lambda x: x[0])
    data.update({
        "candidate_score": evidence["score"],
        "candidate_overlap": round(candidate["overlap"], 4),
        "core_overlap": round(core_overlap, 4),
    })
    # Retain the 30-case development baseline as a fallback. It accepted
    # 14/25 answerable cases and refused all 5 labelled unanswerable ones.
    # The later hard "anchor" filter caused unnecessary refusals, even when
    # a high-scoring source contained a relevant policy statement.
    confirmed = (
        (evidence["score"] >= 18.5321
         and candidate["overlap"] >= 0.30
         and core_overlap >= 0.35)
        # When a short question and the extract share all meaningful terms,
        # the answer can be explicitly supported despite modest BM25 magnitude.
        or (evidence["score"] >= 5
            and candidate["overlap"] >= 0.80
            and core_overlap >= 0.80
            and _anchor_coverage(question, candidate["text"]) >= 0.80)
    )
    if not confirmed and legacy_options:
        old_overlap, _, old_core, old_candidate, old_evidence = max(
            legacy_options, key=lambda x: (x[0], x[1])
        )
        if (old_evidence["score"] >= 18.5321
                and old_overlap >= 0.30 and old_core >= 0.25):
            candidate, evidence, core_overlap = old_candidate, old_evidence, old_core
            confirmed = True
            data.update({
                "candidate_score": evidence["score"],
                "candidate_overlap": round(candidate["overlap"], 4),
                "core_overlap": round(core_overlap, 4),
            })
    # A passage sharing broad university vocabulary is not proof of the
    # specific requested service or entitlement. Require distinctive terms
    # when only half the focused question vocabulary matches.
    anchors = _anchor_terms(question)
    if (confirmed and len(anchors) >= 2 and core_overlap <= 0.50
            and _anchor_coverage(question, candidate["text"]) == 0.0):
        confirmed = False

    # Scores of expanded BM25 queries differ from original raw BM25 scores.
    # Expansion can suggest candidate passages but cannot prove an answer.
    if evidence.get("query_variant") == "vocabulary_expansion":
        confirmed = (
            candidate["overlap"] >= 0.65
            and core_overlap >= 0.65
            and _anchor_coverage(question, candidate["text"]) >= 0.60
            and evidence["score"] > 0
        )
    # These are provisional development thresholds, NOT semantic proof.
    if not confirmed:
        data["status"] = "insufficient_evidence"
        data["refusal_message"] = (
            "I found university material on a related topic, but it doesn't "
            "establish the specific answer. Please check the source documents "
            "below or ask a more precise question."
        )
        return data
    # The cited answer must always be visible among the displayed passages,
    # even if it came from outside the five highest BM25 ranks.
    if not any(item["passage_id"] == evidence["passage_id"]
               for item in data["passages"]):
        data["passages"] = [evidence] + data["passages"][:max(5, k)-1]
    data.update({
        "answer": candidate["text"],
        "refused": False,
        "citation": {key: evidence[key] for key in
                     ["passage_id", "document_id", "source_url", "page_section"]},
        "highlight": {key: candidate[key] for key in ["start", "end", "text"]},
        "selected_score": evidence["score"],
        "status": "source_extract",
    })
    return data

def sample_questions(limit=14):
    """Short and detailed student prompts; not pre-validated answers.

    These are hand-written topics, not copied from the held-out questions.
    The app may refuse if source support cannot be established.
    """
    prompts = [
        "Dormitory prices?",
        "Can I retake an exam?",
        "How do I appeal a grade?",
        "Scholarship requirements?",
        "What is the application deadline?",
        "Can I study remotely?",
        "How do I apply for a dorm room?",
        "Which English certificates are accepted?",
        "Is there a tuition discount?",
        "What documents do international applicants need?",
        "If I fail an exam, how can I register for a retake?",
        "How can a student appeal an admission decision?",
        "How do I pay university tuition fees, and when are they due?",
        "What are the rules for taking courses online during the semester?",
    ]
    return prompts[:max(0, limit)]

def source_list():
    path = ROOT / 'data' / 'sources.csv'
    if not path.exists():
        return []
    with path.open(encoding='utf-8-sig',newline='') as file:
        return [{k: (v or '').strip() for k,v in row.items()} for row in csv.DictReader(file)]