"""Predict student question topics using Daria's saved TF-IDF classifier.

The actual trained model is loaded from models/classifier/tfidf/model.joblib.
No labels or prediction values are fabricated or inferred from search results.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from src.common import Intent

MODEL_DIR = Path(__file__).resolve().parents[2] / "models" / "classifier" / "tfidf"


@lru_cache(maxsize=1)
def _load_model():
    import joblib

    model_path = MODEL_DIR / "model.joblib"
    label_path = MODEL_DIR / "labels.json"
    if not model_path.is_file():
        raise FileNotFoundError(f"Trained classifier was not restored: {model_path}")
    if not label_path.is_file():
        raise FileNotFoundError(f"Classifier labels were not restored: {label_path}")

    labels = json.loads(label_path.read_text(encoding="utf-8"))
    model = joblib.load(model_path)  # Only load the trusted artifact from the team repository.
    # Older sklearn releases expect this parameter, but newer serialized
    # LogisticRegression models may no longer include it.
    from sklearn.linear_model import LogisticRegression

    classifier = model.steps[-1][1] if hasattr(model, "steps") else model
    if isinstance(classifier, LogisticRegression) and not hasattr(classifier, "multi_class"):
        classifier.multi_class = "auto"

    classes = [str(x) for x in model.classes_]
    if len(labels) != len(classes) or set(labels) != set(classes):
        raise ValueError(f"Classifier label mismatch: {labels!r} vs {classes!r}")
    return model, classes


def predict(question: str) -> Intent:
    question = (question or "").strip()
    if not question:
        raise ValueError("A student question is required.")
    model, classes = _load_model()
    probabilities = model.predict_proba([question])[0]
    index = int(probabilities.argmax())
    return Intent(category=classes[index], confidence=float(probabilities[index]))
