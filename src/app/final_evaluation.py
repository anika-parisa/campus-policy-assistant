"""Prepare human ratings once, only after the integrated configuration is frozen.

This module DOES NOT run as part of the application build or notebook setup.
All 30 final answer decisions must be independently assessed by a human.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from src.app.service import ROOT, _refusal_config, answer


def create_manual_rating_sheet(confirm_freeze: bool = False) -> Path:
    if not confirm_freeze:
        raise PermissionError(
            'Final evaluation is protected. Freeze the complete system first; '
            'then rerun with --confirm-freeze.'
        )
    retrieval = json.loads(
        (ROOT / 'models' / 'retrieval' / 'selected.json').read_text(encoding='utf-8')
    )
    if retrieval != {'strategy': 'fixed', 'variant': 'stem'}:
        raise RuntimeError('Unexpected retrieval config; review and freeze it first.')
    config = _refusal_config()
    if not config or config.get("thresholds_validated") is not True:
        raise RuntimeError(
            "The revised answer/refusal rule has not been calibrated and frozen. "
            "Do not execute the held-out final evaluation yet."
        )
    with (ROOT / 'data' / 'questions.csv').open(encoding='utf-8-sig', newline='') as fh:
        final = [r for r in csv.DictReader(fh)
                 if r.get('set_split') == 'retrieval_final']
    if len(final) != 30 or sum(r.get('type') == 'unanswerable' for r in final) != 5:
        raise RuntimeError('The final question split is not the expected protected 30.')
    outdir = ROOT / 'results' / 'answering'
    outdir.mkdir(parents=True, exist_ok=True)
    target = outdir / 'final_manual_rating_template.csv'
    if target.exists():
        raise FileExistsError('Final answers were already exported. Do not rerun or overwrite.')
    fields = ['question_id', 'question', 'predicted_category',
              'system_status', 'refused', 'verbatim_answer', 'document_id',
              'passage_id', 'source_url', 'source_section',
              'human_rating', 'reviewer_notes']
    with target.open('x', encoding='utf-8', newline='') as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        for row in final:
            result = answer(row['question'])
            cite = result.get('citation') or {}
            writer.writerow({
                'question_id': row['question_id'],
                'question': row['question'],
                'predicted_category': (result.get('intent') or {}).get('category'),
                'system_status': result['status'],
                'refused': result['refused'],
                'verbatim_answer': result['answer'],
                'document_id': cite.get('document_id', ''),
                'passage_id': cite.get('passage_id', ''),
                'source_url': cite.get('source_url', ''),
                'source_section': cite.get('page_section', ''),
                'human_rating': '',
                'reviewer_notes': '',
            })
    print('FINAL HUMAN REVIEW FILE CREATED ONCE:', target)
    print('Assign each row one of: correct+supported, correct+unsupported, wrong, correctly refused.')
    return target


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--confirm-freeze', action='store_true',
                        help='Explicitly certify that retrieval, classifier, refusal and evidence are frozen.')
    options = parser.parse_args()
    create_manual_rating_sheet(options.confirm_freeze)
