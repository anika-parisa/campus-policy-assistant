"""Restore and smoke-test Daria's trusted trained topic classifier."""
from __future__ import annotations

import base64
import importlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "models" / "classifier" / "tfidf"

def restore_classifier():
    source = MODEL / "model.joblib.b64"
    labels = MODEL / "labels.json"
    if not source.is_file() or not labels.is_file():
        raise FileNotFoundError("Published trained classifier or labels are missing")
    (MODEL / "model.joblib").write_bytes(
        base64.b64decode(source.read_text(encoding="ascii").strip(), validate=True)
    )
    from src.classification import inference
    importlib.reload(inference)
    inference._load_model.cache_clear()
    sample = inference.predict("How do I apply for student housing?")
    if not sample.category or sample.confidence is None or not 0 <= sample.confidence <= 1:
        raise RuntimeError("Saved classifier could not produce a valid prediction")
    return sample.category, sample.confidence

if __name__ == "__main__":
    print("Saved classification model verified:", *restore_classifier())
