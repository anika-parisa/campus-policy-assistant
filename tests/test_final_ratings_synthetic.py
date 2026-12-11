"""Synthetic-only tests for final evaluation utilities; never read protected questions."""
import csv
import json
from pathlib import Path
import pytest
from src.app import summarize_final_ratings as summ


def _write_ratings(path, labels, refused):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=["question_id", "human_rating", "refused"])
        writer.writeheader()
        for i, (label, flag) in enumerate(zip(labels, refused), start=1):
            writer.writerow({"question_id": f"SYN-{i:03d}",
                             "human_rating": label, "refused": flag})


def test_synthetic_final_summary_requires_complete_human_ratings(tmp_path, monkeypatch):
    monkeypatch.setattr(summ, "ROOT", tmp_path)
    file = tmp_path / "synthetic.csv"
    _write_ratings(file, ["correct+supported"] * 29 + [""], [False] * 30)
    with pytest.raises(ValueError, match="Missing or invalid"):
        summ.summarize(file)
    assert not (tmp_path / "results/answering/final_manual_summary.json").exists()


def test_synthetic_final_summary_counts_correct_refusals(tmp_path, monkeypatch):
    monkeypatch.setattr(summ, "ROOT", tmp_path)
    file = tmp_path / "synthetic.csv"
    _write_ratings(file, ["correct+supported"] * 25 + ["correctly refused"] * 5,
                   [False] * 25 + [True] * 5)
    result = summ.summarize(file)
    assert result["n"] == 30
    assert result["rating_counts"]["correctly refused"] == 5
    assert result["supported_answer_or_correct_refusal_fraction"] == 1.0
    assert (tmp_path / "results/answering/final_manual_summary.json").exists()


def test_synthetic_final_summary_rejects_answer_as_refusal(tmp_path, monkeypatch):
    monkeypatch.setattr(summ, "ROOT", tmp_path)
    file = tmp_path / "synthetic.csv"
    _write_ratings(file, ["correctly refused"] * 30, [False] * 30)
    with pytest.raises(ValueError, match="cannot rate an answered"):
        summ.summarize(file)
