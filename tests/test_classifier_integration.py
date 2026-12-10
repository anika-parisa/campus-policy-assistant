"""Integration checks using the genuine saved classifier, not a mock prediction."""
from __future__ import annotations

import json

from src.classification.inference import MODEL_DIR, predict
from src.app.service import _intent, status


def test_model_artifacts_restored():
    assert (MODEL_DIR / "model.joblib").is_file()
    labels = json.loads((MODEL_DIR / "labels.json").read_text(encoding="utf-8"))
    assert len(labels) >= 6


def test_real_topic_prediction():
    labels = json.loads((MODEL_DIR / "labels.json").read_text(encoding="utf-8"))
    for question in [
        "How do I apply for the dormitory?",
        "Can I appeal my exam grade?",
        "How can I apply for Erasmus?",
    ]:
        prediction = predict(question)
        assert prediction.category in labels
        assert prediction.confidence is not None
        assert 0.0 <= prediction.confidence <= 1.0
        integrated = _intent(question)
        assert integrated["category"] == prediction.category
    assert status()["classifier_assets"] is True
