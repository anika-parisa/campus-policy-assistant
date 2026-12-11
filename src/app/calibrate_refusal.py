"""Calibrate extractive-answer refusal using 30 tuning questions only.

NEVER read the held-out final subset here. The ground-truth answerable labels are
used to compare refusal/answer decisions, not to assert an extracted answer is
factually correct. Human evidence verification remains necessary.
"""
from __future__ import annotations

import csv
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main() -> dict:
    os.environ['CAMPUS_REFUSAL_DISABLE_CONFIG'] = '1'
    from src.app.service import _refusal_config, answer, sample_questions
    _refusal_config.cache_clear()
    source = ROOT / 'data' / 'questions.csv'
    with source.open(encoding='utf-8-sig', newline='') as handle:
        tuning = [row for row in csv.DictReader(handle)
                  if row.get('set_split') == 'retrieval_tuning']
    if len(tuning) != 30:
        raise ValueError(f'Expected exactly 30 retrieval tuning questions; got {len(tuning)}.')
    if sum(r['type'] == 'unanswerable' for r in tuning) != 5:
        raise ValueError('Expected exactly five unanswerable tuning questions.')
    records = []
    for row in tuning:
        result = answer(row['question'])
        records.append({
            'question_id': row['question_id'],
            'question': row['question'],
            'expected_answerable': row['type'] != 'unanswerable',
            'type': row['type'],
            'candidate_available': not result['refused'],
            'candidate_score': result.get('candidate_score'),
            'candidate_overlap': result.get('candidate_overlap'),
            'candidate_document': ((result.get('citation') or {}).get('document_id') or ''),
            'gold_document': row['document_id'],
        })
    # Evaluate thresholds at observed boundaries and simple overlap cutoffs.
    scores = sorted(set([0.0] + [
        round(float(row['candidate_score']) + 0.0001, 4)
        for row in records if row['candidate_score'] is not None
    ]))
    overlaps = [round(x / 20, 2) for x in range(21)]
    combinations = []
    for min_score in scores:
        for min_overlap in overlaps:
            tp = fp = tn = fn = 0
            for row in records:
                predict_answer = (
                    row['candidate_available']
                    and row['candidate_score'] is not None
                    and float(row['candidate_score']) >= min_score
                    and float(row['candidate_overlap']) >= min_overlap
                )
                if row['expected_answerable']:
                    if predict_answer: tp += 1
                    else: fn += 1
                elif predict_answer:
                    fp += 1
                else:
                    tn += 1
            combinations.append({
                'min_retrieval_score': min_score, 'min_sentence_overlap': min_overlap,
                'answerable_accepted': tp, 'answerable_refused': fn,
                'unanswerable_accepted': fp, 'unanswerable_refused': tn,
                'utility': tp - 5 * fp,
            })
    # A cautious balance: penalize an unsupported response more heavily than
    # a missed answer. Still require >= 8/25 answerable questions to be answered.
    viable = [r for r in combinations if r['answerable_accepted'] >= 8]
    if not viable:
        raise RuntimeError('No refusal threshold maintains the minimum answerable coverage.')
    selected = max(
        viable, key=lambda x: (
            x['utility'], x['unanswerable_refused'], x['answerable_accepted'],
            -x['min_retrieval_score'], -x['min_sentence_overlap']
        )
    )
    out = ROOT / 'results' / 'answering'
    out.mkdir(parents=True, exist_ok=True)
    with (out / 'refusal_threshold_candidates.csv').open('w', encoding='utf-8', newline='') as fh:
        writer = csv.DictWriter(fh, fieldnames=list(combinations[0]))
        writer.writeheader()
        writer.writerows(combinations)
    with (out / 'refusal_tuning_diagnostics.csv').open('w', encoding='utf-8', newline='') as fh:
        writer = csv.DictWriter(fh, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)
    config = {
        'method': 'bm25_score_and_sentence_overlap',
        'calibration_split': 'retrieval_tuning',
        'sample_size': len(tuning),
        'n_answerable': 25,
        'n_unanswerable': 5,
        'min_retrieval_score': selected['min_retrieval_score'],
        'min_sentence_overlap': selected['min_sentence_overlap'],
        'tuning_decisions': {k: selected[k] for k in [
            'answerable_accepted', 'answerable_refused',
            'unanswerable_accepted', 'unanswerable_refused'
        ]},
        'limitations': 'Tuning label agreement is not a semantic correctness test. Final 30-answer human evaluation remains unperformed.',
    }
    destination = ROOT / 'models' / 'answering'
    destination.mkdir(parents=True, exist_ok=True)
    (destination / 'refusal_tuning.json').write_text(
        json.dumps(config, indent=2, ensure_ascii=False) + '\n', encoding='utf-8'
    )
    os.environ.pop('CAMPUS_REFUSAL_DISABLE_CONFIG', None)
    _refusal_config.cache_clear()
    examples = sample_questions()
    actual = [x for x in examples if x.startswith('Refusal example (tuning)')]
    print('REFUSAL TUNING (not final evaluation): ' + json.dumps(config))
    print('VERIFIED REFUSAL EXAMPLES: ' + json.dumps(actual))
    return config


if __name__ == '__main__':
    main()
