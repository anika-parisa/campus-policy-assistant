"""Measure 50+ integrated CPU responses using classification/development questions only.

Do not evaluate held-out final questions before the system is frozen.
"""
from __future__ import annotations

import csv
import json
import platform
import statistics
import time
from pathlib import Path

from src.app.service import ROOT, answer


def benchmark(n: int = 50) -> dict:
    if n < 50:
        raise ValueError('CPU benchmark must use at least 50 questions.')
    path = ROOT / 'data' / 'questions.csv'
    with path.open(encoding='utf-8-sig', newline='') as source:
        rows = [r for r in csv.DictReader(source)
                if r.get('set_split') == 'classification' and r.get('question')]
    if len(rows) < n:
        raise RuntimeError(f'Need {n} development questions; only {len(rows)} available.')
    # Warm up model loading once so run-to-run latency is comparable.
    answer(rows[0]['question'])
    measured = []
    for row in rows[:n]:
        begin = time.perf_counter()
        response = answer(row['question'])
        elapsed = (time.perf_counter() - begin) * 1000
        measured.append({
            'question_id': row['question_id'],
            'milliseconds': round(elapsed, 2),
            'refused': response['refused'],
            'predicted_intent': response['intent']['category'],
            'status': response['status'],
        })
    output = ROOT / 'results' / 'deployment'
    output.mkdir(parents=True, exist_ok=True)
    with (output / 'cpu_latency.csv').open('w', encoding='utf-8', newline='') as fh:
        writer = csv.DictWriter(fh, fieldnames=list(measured[0]))
        writer.writeheader()
        writer.writerows(measured)
    summary = {
        'n': len(measured),
        'median_ms': round(statistics.median(r['milliseconds'] for r in measured), 2),
        'mean_ms': round(statistics.mean(r['milliseconds'] for r in measured), 2),
        'max_ms': round(max(r['milliseconds'] for r in measured), 2),
        'python': platform.python_version(),
        'processor': platform.processor() or platform.machine(),
        'platform': platform.platform(),
        'split': 'classification',
        'note': 'CPU integrated latency on development questions; not final answer quality.',
    }
    (output / 'cpu_latency_summary.json').write_text(
        json.dumps(summary, indent=2) + '\n', encoding='utf-8'
    )
    print('CPU DEVELOPMENT BENCHMARK: ' + json.dumps(summary))
    return summary


if __name__ == '__main__':
    benchmark()
