"""Development-only diagnostic for the provisional evidence-first answering rule.

This does NOT calibrate a new threshold or evaluate the protected final split.
Human verification of citations and extracted answers remains necessary.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main() -> dict:
    from src.app.service import answer
    source = ROOT / "data" / "questions.csv"
    with source.open(encoding="utf-8-sig", newline="") as handle:
        tuning = [row for row in csv.DictReader(handle)
                  if row.get("set_split") == "retrieval_tuning"]
    if len(tuning) != 30 or sum(r["type"] == "unanswerable" for r in tuning) != 5:
        raise ValueError("Expected 30 tuning cases including five unanswerable cases.")

    diagnostics = []
    for row in tuning:
        result = answer(row["question"])
        diagnostics.append({
            "question_id": row["question_id"],
            "expected_answerable": row["type"] != "unanswerable",
            "produced_extract": not result["refused"],
            "candidate_overlap": result.get("candidate_overlap"),
            "source_document": (result.get("citation") or {}).get("document_id", ""),
            "decision_status": result["status"],
            "retrieval_score": result.get("candidate_score"),
            "sentence_overlap": result.get("candidate_overlap"),
            "question": row["question"],
            "answer_excerpt": (result.get("answer") or "")[:180],
        })

    accepted = sum(r["expected_answerable"] and r["produced_extract"]
                   for r in diagnostics)
    missed = sum(r["expected_answerable"] and not r["produced_extract"]
                 for r in diagnostics)
    unsupported = sum(not r["expected_answerable"] and r["produced_extract"]
                      for r in diagnostics)
    correctly_refused = sum(not r["expected_answerable"] and not r["produced_extract"]
                            for r in diagnostics)
    config = {
        "method": "source_overlap_v3",
        "calibration_split": "retrieval_tuning",
        "sample_size": 30,
        "n_answerable": 25,
        "n_unanswerable": 5,
        "thresholds_validated": False,
        "tuning_decisions": {
            "answerable_accepted": accepted,
            "answerable_refused": missed,
            "unanswerable_accepted": unsupported,
            "unanswerable_refused": correctly_refused,
        },
        "limitations": (
            "Exploratory tuning-set diagnostics only. No human semantic "
            "verification or held-out final evaluation has been completed."
        ),
    }
    out = ROOT / "results" / "answering"
    out.mkdir(parents=True, exist_ok=True)
    with (out / "evidence_first_tuning_diagnostics.csv").open(
        "w", encoding="utf-8", newline=""
    ) as handle:
        writer = csv.DictWriter(handle, fieldnames=list(diagnostics[0]))
        writer.writeheader()
        writer.writerows(diagnostics)
    destination = ROOT / "models" / "answering"
    destination.mkdir(parents=True, exist_ok=True)
    (destination / "refusal_tuning.json").write_text(
        json.dumps(config, indent=2) + "\n", encoding="utf-8"
    )
    from src.app.service import _refusal_config
    _refusal_config.cache_clear()
    # Review only development tuning cases; no final questions or labels accessed.
    print("DEVELOPMENT UNANSWERABLE CASES:", json.dumps([
        {key: item[key] for key in ("question_id", "produced_extract",
         "retrieval_score", "sentence_overlap", "question", "answer_excerpt")}
        for item in diagnostics if not item["expected_answerable"]
    ]))
    print("DEVELOPMENT DIAGNOSTICS (NOT FINAL EVALUATION):", json.dumps(config))
    return config


if __name__ == "__main__":
    main()
