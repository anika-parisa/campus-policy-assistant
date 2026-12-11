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

DISCLAIMER = "Research prototype, not official university advice. Verify the original document."
STOP = set('a an and are as at be by can do does for from how i in is it of on or the this to was what when where which who will with you your my there me'.split())
ROOT = Path(__file__).resolve().parents[2]
WORD = re.compile(r"[a-zA-Z0-9]+")
SENTENCE = re.compile(r"[^.!?\n]+(?:[.!?]+|(?=\n)|$)", re.M)

# Search a wider set of BM25 passages before selecting evidence. The original
# top-five cutoff frequently missed the relevant university policy entirely.
EVIDENCE_SEARCH_K = 40
# Preserve the previous tuning rule as a fallback while testing new coverage.
LEGACY_MIN_BM25 = 18.5321
LEGACY_MIN_OVERLAP = 0.30


@lru_cache(maxsize=1)
def _stemmer():
    try:
        from nltk.stem.snowball import SnowballStemmer
        return SnowballStemmer("english")
    except ImportError:
        return None


def terms(text):
    stemmer = _stemmer()
    words = [t for t in WORD.findall(text.lower()) if t not in STOP and len(t) > 1]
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
        if not stripped:
            continue
        start = match.start() + len(raw) - len(raw.lstrip())
        end = start + len(stripped)
        shared = q & terms(stripped)
        if len(shared) < min(2, len(q)):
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
            'refusal_method': 'provisional_evidence_first_v2',
            'refusal_tuning_valid_for_current_rule': False}


def answer(question: str, k: int = 5) -> dict:
    question = (question or '').strip()
    if not question:
        raise ValueError('A question is required.')
    config = _refusal_config()
    data = {'question': question, 'answer': '', 'refused': True, 'refusal_message': '',
            'citation': None, 'highlight': None, 'intent': _intent(question),
            'passages': [], 'disclaimer': DISCLAIMER,
            'status': 'unavailable', 'threshold': config,
            'evaluation_state': 'PROVISIONAL — revised retrieval/answer rule; recalibration required'}
    try:
        hits = _retriever().search(question, k=max(k, EVIDENCE_SEARCH_K))
    except (FileNotFoundError, ImportError, OSError, ModuleNotFoundError) as exc:
        data['refusal_message'] = f'Retrieval assets could not be loaded ({type(exc).__name__}).'
        return data
    passages = []
    options = []
    legacy_options = []
    for rank, hit in enumerate(hits):
        p = hit.passage
        score = float(hit.score)
        if not math.isfinite(score):
            continue
        passage = {'passage_id': p.passage_id, 'document_id': p.document_id,
                   'source_url': p.source_url, 'page_section': p.page_section,
                   'text': p.text, 'score': round(score, 4), 'rank': rank + 1}
        passage_title_score = _title_overlap(question, passage)
        passage['title_overlap'] = round(passage_title_score, 4)
        passages.append(passage)
        candidate = choose_sentence(question, p.text)
        if candidate:
            # Sentence match is primary; document-title alignment breaks ties.
            # Do not use any question-set gold labels at inference time.
            rank_score = (
                candidate["overlap"]
                + min(0.20, 0.35 * passage_title_score)
                + 0.04 / (rank + 1)
            )
            options.append((rank_score, candidate, passage))
            if rank < 5:
                legacy_options.append((candidate['overlap'], -rank, candidate, passage))
    # Show the most helpful source matches, not 40 raw passages.
    data['passages'] = sorted(
        passages, key=lambda x: (x['title_overlap'], x['score']), reverse=True
    )[:max(5, k)]
    if not passages:
        data['status'] = 'refused'
        data['refusal_message'] = _related_source_message([])
        return data
    if not options:
        data['status'] = 'refused'
        data['refusal_message'] = _related_source_message(data['passages'])
        return data
    _, candidate, evidence = max(options, key=lambda x: x[0])
    data.update({'candidate_score': evidence['score'],
                 'candidate_overlap': round(candidate['overlap'], 4)})
    # The previous absolute BM25 cutoff (18.5321) refused 11/25 answerable
    # tuning questions. BM25 is corpus-relative, not an answer confidence score.
    # This evidence-first rule is PROVISIONAL until recalibrated on tuning data.
    lexical_support = candidate['overlap']
    title_support = evidence.get('title_overlap', 0.0)
    sufficient_evidence = (
        lexical_support >= 0.70
        or (lexical_support >= 0.50 and title_support >= 0.25)
    )
    # Retain previously accepted cases unless new evidence contradicts them.
    # This fallback must be checked against the 30 tuning questions and is not
    # a new held-out performance claim.
    if not sufficient_evidence and legacy_options:
        _, _, old_candidate, old_evidence = max(
            legacy_options, key=lambda x: (x[0], x[1])
        )
        if (old_evidence['score'] >= LEGACY_MIN_BM25
                and old_candidate['overlap'] >= LEGACY_MIN_OVERLAP):
            candidate, evidence = old_candidate, old_evidence
            sufficient_evidence = True
            data.update({
                'candidate_score': evidence['score'],
                'candidate_overlap': round(candidate['overlap'], 4),
            })
    if not sufficient_evidence:
        data['status'] = 'related_sources_only'
        data['refusal_message'] = _related_source_message(data['passages'])
        data['related_excerpt'] = candidate['text']
        data['related_source'] = {key: evidence[key]
                                  for key in ['passage_id', 'document_id', 'source_url', 'page_section']}
        return data
    data.update({'answer': candidate['text'], 'refused': False,
                 'citation': {key: evidence[key]
                              for key in ['passage_id', 'document_id', 'source_url', 'page_section']},
                 'highlight': {key: candidate[key] for key in ['start', 'end', 'text']},
                 'selected_score': evidence['score'],
                 'status': 'candidate_unverified'})
    return data


def sample_questions(limit=14):
    """Provide safe development questions and real, tuning-only refusal examples."""
    path = ROOT / 'data' / 'questions.csv'
    if not path.exists():
        path = ROOT / 'questions_team.csv'
    if not path.exists():
        return []
    with path.open(encoding='utf-8-sig', newline='') as file:
        rows = list(csv.DictReader(file))
    seen, result = set(), []
    for row in rows:
        if row.get('set_split') != 'classification' or not row.get('question'):
            continue
        category = row.get('intent', 'other')
        if category not in seen:
            seen.add(category)
            result.append(f"{category.replace('_',' ').title()} · {row['question']}")
        if len(result) >= min(limit, 7):
            break
    # Only include tuning-set examples which the CURRENT integrated app actually refuses.
    # These are examples of observed prototype behaviour, not a held-out accuracy claim.
    examples = 0
    for row in rows:
        if row.get('set_split') not in ('retrieval_tuning', 'tuning'):
            continue
        if row.get('type') != 'unanswerable' or not row.get('question'):
            continue
        try:
            if answer(row['question'])['refused']:
                result.append(f"Refusal example (tuning) · {row['question']}")
                examples += 1
        except (RuntimeError, ValueError, OSError):
            continue
        if examples >= 4 or len(result) >= limit:
            break
    return result[:limit]


def source_list():
    path = ROOT / 'data' / 'sources.csv'
    if not path.exists():
        return []
    with path.open(encoding='utf-8-sig',newline='') as file:
        return [{k: (v or '').strip() for k,v in row.items()} for row in csv.DictReader(file)]