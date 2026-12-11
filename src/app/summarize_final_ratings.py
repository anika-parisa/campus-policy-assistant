"""Summarize manually reviewed held-out answer ratings. Never changes the model."""
from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ALLOWED = {
    "correct+supported",
    "correct+unsupported",
    "wrong",
    "correctly refused",
}

def summarize(path=None) -> dict:
    file = Path(path) if path else (
        ROOT / "results" / "answering" / "final_manual_rating_template.csv"
    )
    if not file.is_file():
        raise FileNotFoundError(f"Manual review file not found: {file}")
    with file.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if len(rows) != 30:
        raise ValueError(f"Expected 30 rated held-out responses, found {len(rows)}")
    labels = [str(row.get("human_rating", "")).strip().lower() for row in rows]
    invalid = [(i + 1, label) for i, label in enumerate(labels) if label not in ALLOWED]
    if invalid:
        raise ValueError(
            f"Missing or invalid human ratings at rows: {invalid}. "
            f"Allowed: {sorted(ALLOWED)}"
        )
    if len({row.get("question_id") for row in rows}) != 30:
        raise ValueError("Duplicate or missing question identifiers.")
    for index, (row, label) in enumerate(zip(rows, labels), start=1):
        refused = str(row.get("refused", "")).strip().lower() in {"true", "1", "yes"}
        if label == "correctly refused" and not refused:
            raise ValueError(f"Row {index}: cannot rate an answered response as correctly refused.")
        if label in {"correct+supported", "correct+unsupported"} and refused:
            raise ValueError(f"Row {index}: cannot rate a refusal as an extracted answer.")
    counts = Counter(labels)
    summary = {
        "n": 30,
        "rating_counts": {key: counts.get(key, 0) for key in sorted(ALLOWED)},
        "correct_and_supported_fraction": counts.get("correct+supported", 0) / 30,
        "supported_answer_or_correct_refusal_fraction": (
            counts.get("correct+supported", 0) + counts.get("correctly refused", 0)
        ) / 30,
        "rated_refusals": sum(
            str(row.get("refused", "")).strip().lower() in {"true", "1", "yes"}
            for row in rows
        ),
        "evaluated_system": "required_frozen_extractive_baseline",
        "note": "Descriptive final held-out ratings; not used for threshold tuning.",
    }
    out = ROOT / "results" / "answering" / "final_manual_summary.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("x", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2)
        handle.write("\n")
    print(json.dumps(summary, indent=2))
    return summary

if __name__ == "__main__":
    summarize()
