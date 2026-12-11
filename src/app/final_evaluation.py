"""Prepare human ratings once, only after the integrated configuration is frozen.

This module DOES NOT run as part of the application build or notebook setup.
All 30 final answer decisions must be independently assessed by a human.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from src.app.service import ROOT, _refusal_config, answer



FREEZE_PATH = ROOT / "models" / "answering" / "frozen_baseline.json"
# Optional generative experiments are intentionally excluded.
FROZEN_FILES = [
    "src/app/service.py",
    "src/app/api.py",
    "src/classification/inference.py",
    "src/retrieval/inference.py",
    "src/retrieval/build_index.py",
    "src/retrieval/chunking.py",
    "src/common.py",
    "models/classifier/tfidf/model.joblib.b64",
    "models/classifier/tfidf/model.joblib",
    "models/retrieval/fixed.csv",
    "models/retrieval/fixed_stem.pkl",
    "models/classifier/tfidf/labels.json",
    "models/retrieval/selected.json",
    "models/answering/refusal_tuning.json",
    "data/sources.csv",
    "assets/retrieval_handoff.zip.b64",
    "data/questions.csv",
]


def _fingerprints() -> dict:
    hashes = {}
    for name in FROZEN_FILES:
        path = ROOT / name
        if not path.is_file():
            raise FileNotFoundError(f"Cannot freeze: missing required file {name}")
        hashes[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    return hashes


def freeze_baseline(*, confirm_reviewed: bool = False) -> Path:
    """Human-controlled freeze step. Does not read the held-out questions."""
    if not confirm_reviewed:
        raise PermissionError(
            "Review development-only answer/refusal diagnostics and verify "
            "component handoffs first; then explicitly attest with --attest-reviewed."
        )
    config = _refusal_config()
    if not config or config.get("calibration_split") != "retrieval_tuning":
        raise RuntimeError("Run and review development tuning before freezing.")
    expected = config.get("tuning_decisions") or {}
    if "answerable_accepted" not in expected or "unanswerable_refused" not in expected:
        raise RuntimeError("Missing development decision counts.")
    FREEZE_PATH.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "status": "human_attested_frozen",
        "frozen_at_utc": datetime.now(timezone.utc).isoformat(),
        "selection_note": (
            "Human attestation: model choice, code, dataset, reference evidence "
            "and development refusal trade-off were reviewed before final export."
        ),
        "files_sha256": _fingerprints(),
        "development_diagnostics": config,
    }
    # Never overwrite: the final set may only be exported against one freeze.
    with FREEZE_PATH.open("x", encoding="utf-8") as handle:
        json.dump(record, handle, indent=2)
        handle.write("\n")
    print("BASELINE FROZEN. Do not edit the recorded files:", FREEZE_PATH)
    return FREEZE_PATH


def _check_frozen_baseline() -> None:
    if not FREEZE_PATH.is_file():
        raise RuntimeError(
            "No frozen baseline found. Review development results and run "
            "python -m src.app.final_evaluation --freeze-baseline --attest-reviewed "
            "before the one-time final export."
        )
    record = json.loads(FREEZE_PATH.read_text(encoding="utf-8"))
    if record.get("status") != "human_attested_frozen":
        raise RuntimeError("Invalid freeze record.")
    if record.get("files_sha256") != _fingerprints():
        raise RuntimeError(
            "The baseline has changed since freeze. Do not run the protected "
            "test. Reconcile changes without inspecting final test responses."
        )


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
    _check_frozen_baseline()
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
    # Compute ALL 30 answers before creating any file. A runtime exception must
    # not leave behind a partial output that blocks the one-time export.
    records = []
    for row in final:
        result = answer(row['question'])
        cite = result.get('citation') or {}
        records.append({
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
    if len(records) != 30 or len({r['question_id'] for r in records}) != 30:
        raise RuntimeError('Invalid final output: expected 30 unique questions.')
    with target.open('x', encoding='utf-8-sig', newline='') as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        writer.writerows(records)
    print('FINAL HUMAN REVIEW FILE CREATED ONCE:', target)
    print('Assign each row one of: correct+supported, correct+unsupported, wrong, correctly refused.')
    return target


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--confirm-freeze', action='store_true',
                        help='Export protected final responses once, after baseline freeze.')
    parser.add_argument('--freeze-baseline', action='store_true',
                        help='Record reviewed baseline file fingerprints WITHOUT running final evaluation.')
    parser.add_argument('--attest-reviewed', action='store_true',
                        help='Explicit human attestation after development review (no final test access).')
    options = parser.parse_args()
    if options.freeze_baseline and options.confirm_freeze:
        parser.error('Choose either --freeze-baseline or --confirm-freeze, not both.')
    if options.freeze_baseline:
        freeze_baseline(confirm_reviewed=options.attest_reviewed)
    elif options.confirm_freeze:
        create_manual_rating_sheet(confirm_freeze=True)
    else:
        parser.print_help()
