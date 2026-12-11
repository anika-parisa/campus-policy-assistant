# interface for the app: predict(question) -> {"category": ..., "score": ...}.
# default model is tfidf; pass name="xlmr" if that one is selected (its folder must be in models/classifier/).
import json

from cls_common import MODELS

_cache = {}


def _load(name):
    if name not in _cache:
        labels = json.loads((MODELS / name / "labels.json").read_text())
        if name == "tfidf":
            import joblib
            _cache[name] = (joblib.load(MODELS / name / "model.joblib"), None, labels)
        else:
            from transformers import AutoModelForSequenceClassification, AutoTokenizer
            _cache[name] = (AutoModelForSequenceClassification.from_pretrained(MODELS / name),
                            AutoTokenizer.from_pretrained(MODELS / name), labels)
    return _cache[name]


def predict(question, name="tfidf"):
    model, tok, labels = _load(name)
    if name == "tfidf":
        probs = model.predict_proba([question])[0]
    else:
        import torch
        with torch.no_grad():
            probs = torch.softmax(model(**tok(question, return_tensors="pt", truncation=True, max_length=64)).logits, -1)[0].numpy()
    i = int(probs.argmax())
    return {"category": labels[i], "score": float(probs[i])}
