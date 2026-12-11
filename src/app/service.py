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

from src.app.paraphrase import FILLER, concept_terms, normalized_text, search_variants

DISCLAIMER = "Research prototype, not official university advice. Verify the original document."
STOP = set('a an and are as at be by can do does for from how i in is it of on or the this to was what when where which who will with you your my there me'.split())
ROOT = Path(__file__).resolve().parents[2]
WORD = re.compile(r"[a-zA-Z0-9]+")
SENTENCE = re.compile(r".+?(?:[!?]+(?=\s|$)|\.(?=\s+[A-Z]|$)(?<!\b[A-Z]\.)|\n|$)", re.M)

# Search a wider set of BM25 passages before selecting evidence. The wider search lets the answer layer examine more source candidates.
EVIDENCE_SEARCH_K = 40
# Preserve the previous tuning rule as a fallback while testing new coverage.
# Only subject-matter policy questions are answered by this research prototype.
GENERIC = set("student students university vilnius tech policy policies information know need ask tell please can could would should what where when how do does is are there for from about study studies studying help".split())
ACADEMIC = set("admission admissions apply application applicant enrol enroll bachelor bachelors master masters degree course programme program semester exam exams grades grading grade appeal appeals academic credits ects thesis internship dissertation library libraries desk dormitory dormitories dorm housing accommodation room tuition scholarship scholarships fees fee discount payment residence permit visa immigration erasmus exchange mobility learning agreement partial student students university registration graduation diploma documents transcript assessment schedule lecturer faculty university study semester campus policy ai chatbot chatgpt refund refunds resit retake appeals ethics".split())
OFF_TOPIC = set("weather temperature forecast football soccer match recipe cooking dinner celebrity movie movies bitcoin stock price joke jokes song lyrics horoscope dating capital country president girlfriend boyfriend pizza traffic flights hotel restaurant".split())
GREETING = {"hi", "hello", "hey", "thanks", "thank you", "good morning", "good evening"}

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
    if len(raw_words) >= 1 and (raw_words & ACADEMIC or
                                concept_terms(raw) & ACADEMIC):
        return "policy"
    if len(raw_words) >= 3:
        return "policy"
    return "out_of_scope"


def _focused_terms(text):
    return terms(text) - terms(' '.join(GENERIC))


# Broad academic subject names are not evidence of a specific policy.
TOPIC_TERMS = set(
    "admission admissions application international student students university "
    "college campus study studies academic semester examination exam exams grade "
    "grading dormitory dormitories dorm housing accommodation tuition fee fees "
    "scholarship visa residence permit policy rules programme program degree "
    "course credits learning exchange".split()
)
NON_ANCHORS = set("live living give provide offer require requirement".split())


def _anchor_terms(question):
    stemmer = _stemmer()
    ignored = TOPIC_TERMS | NON_ANCHORS
    ignored = terms(" ".join(ignored))
    return _focused_terms(question) - ignored


def _anchor_coverage(question, sentence):
    anchors = _anchor_terms(question)
    if not anchors:
        return 1.0
    return len(anchors & terms(sentence)) / len(anchors)


def _question_kind(question):
    q = normalized_text(question).strip()
    if re.search(r"\b(when|deadline|date|how long|what time|which months?)\b", q):
        return "when"
    if re.search(r"\b(how much|cost|price|amount|rent)\b", q) or re.fullmatch(r"[\w\s]*(?:prices?|fees?|costs?)\??", q):
        if not re.search(r"\b(discount|refund|pay less|waiv\w*)\b", q):
            return "money"
    if re.search(r"\b(how many|number of|minimum score|passing grade|maximum|minimum)\b", q):
        return "quantity"
    if re.search(r"\b(how|steps|procedure|apply|register|submit)\b", q):
        return "procedure"
    if re.match(r"^(can|could|may|is|are|do|does|must|should|will)\b", q):
        return "yes_no"
    return "general"


def _sentence_usable(question, sentence):
    t = sentence["text"]
    if len(t) < 8 or len(t) > 800:
        return False
    if "http" in t and len(t) > 320:
        return False
    kind = _question_kind(question)
    if kind == "when":
        return bool(re.search(r"\b(\d{1,2}[:./-]\d{1,2}|20\d{2}|january|february|march|april|may|june|july|august|september|october|november|december|day|month|week|semester|deadline|before|after)\b", t.lower()))
    if kind == "money":
        # A section number or a year is not a monetary answer.
        has_amount = bool(re.search(r"(?:\b\d[\d., ]*\s*(?:eur(?:os?)?\b|€)|(?:€|\beur\b)\s*\d|\bfree of charge\b|\bno charge\b|\bfree\b)", t.lower()))
        if not has_amount:
            return False
        # A refundable deposit is not the price of accommodation.
        qconcepts = concept_terms(question)
        tconcepts = concept_terms(t)
        if "dormitory" in qconcepts and "deposit" not in qconcepts:
            if "deposit" in tconcepts and not ({"rent", "month", "monthly", "night", "daily"} & tconcepts):
                return False
        return True
    if kind == "quantity":
        return bool(re.search(r"\d", t))
    if kind == "yes_no":
        # Do not infer permission/denial from a mere topic mention.
        return bool(re.search(
            r"\b(can|cannot|may|must|allowed|permitted|prohibited|required|"
            r"eligible|not|never|available|forbidden|non-refundable|shall|need|accepted|accept)\b",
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
    words = [t for t in concept_terms(text) if t not in (STOP | FILLER) and (len(t) > 1 or t.isdigit())]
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


def _candidate_spans(question, passage_text):
    """Enumerate verbatim candidates, including adjacent context, without generating text."""
    q = _focused_terms(question)
    if not q:
        return
    matches = list(SENTENCE.finditer(passage_text))
    spans = [(m.start(), m.end()) for m in matches]
    # Adjacent sentences can supply the condition or value missing from a fragment.
    spans += [(a.start(), b.end()) for a, b in zip(matches, matches[1:])
              if b.end() - a.start() <= 800]
    for span_start, span_end in spans:
        raw = passage_text[span_start:span_end]
        stripped = raw.strip()
        if not stripped or len(stripped) < 8:
            continue
        if not _sentence_usable(question, {"text": stripped}):
            continue
        start = span_start + len(raw) - len(raw.lstrip())
        end = start + len(stripped)
        shared = q & terms(stripped)
        if len(shared) < (1 if len(q) <= 2 else 2):
            continue
        score = len(shared) / max(len(q), 1)
        yield dict(text=stripped, start=start, end=end, overlap=score)


def choose_sentence(question, passage_text):
    """Return the best candidate for compatibility with the original API."""
    return max(_candidate_spans(question, passage_text),
               key=lambda c: (c["overlap"], -len(c["text"])), default=None)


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
            'refusal_method': 'bm25_concept_evidence_post_final_v5',
            'refusal_tuning_valid_for_current_rule': False}


@lru_cache(maxsize=1)
def _concept_index(retriever):
    """Secondary normalized BM25 index over the actual deployed source rows.

    Metadata is used to find evidence, never as proof of the answer.
    """
    from rank_bm25 import BM25Okapi
    rows = retriever.c.to_dict("records")
    tokens = [
        sorted(terms(str(row["text"]) + " " + str(row["page_section"])))
        for row in rows
    ]
    return rows, BM25Okapi(tokens)


def _retrieved_hits(question, k):
    """Preserve teammate retrieval and add a normalized concept search."""
    retriever = _retriever()
    queries = search_variants(question)
    original = retriever.search(queries[0], k=max(k, EVIDENCE_SEARCH_K))
    lists = [original] + [retriever.search(q, k=EVIDENCE_SEARCH_K // 2)
                          for q in queries[1:]]
    if hasattr(retriever, "c") and _focused_terms(question):
        from src.common import Hit, Passage
        rows, index = _concept_index(retriever)
        scores = index.get_scores(sorted(_focused_terms(question)))
        order = sorted(range(len(rows)), key=lambda i: float(scores[i]), reverse=True)
        supplemental = []
        for i in order[:EVIDENCE_SEARCH_K // 2]:
            if float(scores[i]) <= 0:
                continue
            row = rows[i]
            p = Passage(**{key: str(row[key]) for key in
                          ["passage_id", "document_id", "source_url", "page_section", "text"]})
            supplemental.append(Hit(p, float(scores[i])))
        lists.append(supplemental)
    # Fuse ranks rather than comparing absolute scores from different indices.
    fused = {}
    for query_index, hits in enumerate(lists):
        for rank, hit in enumerate(hits):
            if not math.isfinite(float(hit.score)) or float(hit.score) <= 0:
                continue
            key = (hit.passage.document_id, hit.passage.passage_id)
            if key not in fused:
                fused[key] = [hit, query_index, 0.0]
            fused[key][2] += 1.0 / (30 + rank + 1)
    return [(v[0], v[1]) for v in sorted(fused.values(), key=lambda v: v[2], reverse=True)]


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
            'evaluation_state': 'V2 POST-EVALUATION — source extracts; correctness not independently validated'}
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
            "query_variant": "original" if query_index == 0 else "normalized_search",
        }
        title_score = _title_overlap(question, passage)
        passage["title_overlap"] = round(title_score, 4)
        passages.append(passage)
        passage_words = terms(p.text)
        core_in_passage = len(core & passage_words) / len(core)
        # Test all spans in each candidate passage, not only its top sentence.
        for candidate in _candidate_spans(question, p.text):
            sentence_words = terms(candidate["text"])
            core_in_sentence = len(core & sentence_words) / len(core)
            candidate["core_overlap"] = core_in_sentence
            relevance = (0.72 * core_in_sentence + 0.12 * core_in_passage
                         + 0.10 * title_score + 0.06 / (rank + 1)
                         - 0.015 * len(candidate["text"]) / 800)
            options.append((relevance, core_in_sentence, candidate, passage))
    data["passages"] = sorted(
        passages, key=lambda x: (x["title_overlap"], -x["rank"]), reverse=True
    )[:max(5, k)]
    if not passages:
        data["status"] = "no_retrieval"
        data["refusal_message"] = "No matching university document was found for this question."
        return data
    if not options:
        data["status"] = "insufficient_evidence"
        data["refusal_message"] = _related_source_message(passages)
        return data
    # Evaluate ALL candidate passages before refusing: a higher-ranked
    # lexical match may fail the answer-type or specificity checks.
    def supported(option):
        _, coverage, cand, ev = option
        anchors = _anchor_terms(question)
        anchor_coverage = _anchor_coverage(question, cand["text"])
        candidate_terms = terms(cand["text"])
        missing = anchors - candidate_terms
        # Unmatched concrete constraints cannot be justified by a high BM25
        # score. A single missing term can change the requested entitlement.
        if missing:
            return False
        if not _sentence_usable(question, cand):
            return False
        # A low absolute BM25 score is normal for short / paraphrased queries.
        # Require much stronger concept coverage instead of the old hard score.
        if coverage >= 0.80 and cand["overlap"] >= 0.75:
            # Very broad one-word queries are better served by source links.
            if len(core) == 1 and _question_kind(question) == "general":
                return False
            return ev["score"] > 0
        # Longer queries may include terms located elsewhere in the source.
        # Do not let generic topic words alone establish the answer.
        return (bool(anchors) and anchor_coverage == 1.0
                and coverage >= 0.60 and cand["overlap"] >= 0.60
                and len(core & terms(ev["text"])) / len(core) >= 0.80
                and ev["score"] > 0)

    accepted = [item for item in options if supported(item)]
    if not accepted:
        data["status"] = "insufficient_evidence"
        data["refusal_message"] = _related_source_message(passages)
        return data
    _, core_overlap, candidate, evidence = max(accepted, key=lambda x: x[0])
    data.update({
        "candidate_score": evidence["score"],
        "candidate_overlap": round(candidate["overlap"], 4),
        "core_overlap": round(core_overlap, 4),
    })
    # The cited answer must always be visible among the displayed passages,
    # even if it came from outside the five highest BM25 ranks.
    data["passages"] = [evidence] + [
        p for p in data["passages"]
        if (p["document_id"], p["passage_id"]) !=
           (evidence["document_id"], evidence["passage_id"])
    ][:max(5, k)-1]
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

def sample_questions(limit=28):
    """Illustrative student questions, not a curated answer key."""
    prompts = [
        "Dormitory prices?",
        "Exam retakes?",
        "Grade appeals?",
        "Tuition refunds?",
        "Scholarship requirements?",
        "Internship rules?",
        "AI usage rules?",
        "Application deadlines?",
        "How do I apply for a dorm room?",
        "What English certificates are accepted?",
        "Can I get a tuition fee discount?",
        "How do I register for an exam retake?",
        "How are exchange credits recognised?",
        "How do I apply for a residence permit?",
        "What documents do I need to apply for admission?",
        "How much does student accommodation cost?",
        "What should I do if I disagree with my exam mark?",
        "Can I use ChatGPT when writing a university assignment?",
        "If I fail my exam, what are the rules for taking it again?",
        "How can I get my tuition payments back if I cannot start my studies?",
        "What happens to my study credits when I return from an exchange semester?",
        "I am an international student applying for a bachelor's degree. Which documents do I need?",
        "What are the rules for submitting and defending a final thesis?",
        "How does the university recognise qualifications obtained in another country?",
        "Does the university offer support for students with individual needs?",
        "What is the university policy on academic dishonesty?",
        "Does the university offer free pet insurance?",
        "What will the weather be tomorrow?",
    ]
    return prompts[:max(0, limit)]

def source_list():
    path = ROOT / 'data' / 'sources.csv'
    if not path.exists():
        return []
    with path.open(encoding='utf-8-sig',newline='') as file:
        return [{k: (v or '').strip() for k,v in row.items()} for row in csv.DictReader(file)]