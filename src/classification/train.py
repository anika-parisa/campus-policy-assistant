#tfidf: TF-IDF word 1-2 grams + logistic regression (class-balanced).
#xlmr:  xlm-roberta-base fine-tuned; the epoch with the best validation macro-F1 is kept.
#usage: python train.py --model tfidf|xlmr (trains on train, saves to models/classifier/<model>)
import argparse
import json

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.pipeline import make_pipeline

from cls_common import CAT_COL, MODELS, Q_COL, load_split

XLMR = "xlm-roberta-base"


def fit_tfidf(tr, seed):
    # lbfgs is deterministic, so the seed does not change this model (spread will be 0)
    model = make_pipeline(TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True), LogisticRegression(max_iter=2000, class_weight="balanced", random_state=seed))
    return model.fit(tr[Q_COL], tr[CAT_COL])


def xlmr_predict(model, tok, texts, labels):
    import torch
    model.eval()
    out = []
    with torch.no_grad():
        for i in range(0, len(texts), 32):
            b = tok(list(texts[i:i + 32]), padding=True, truncation=True, max_length=64, return_tensors="pt")
            out += model(**b.to(model.device)).logits.argmax(-1).cpu().tolist()
    return [labels[i] for i in out]


def fit_xlmr(tr, va, labels, seed, epochs=10, lr=3e-5, bs=16):
    import torch
    import torch.nn.functional as F
    from transformers import AutoModelForSequenceClassification, AutoTokenizer, get_linear_schedule_with_warmup
    torch.manual_seed(seed)
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    tok = AutoTokenizer.from_pretrained(XLMR)
    model = AutoModelForSequenceClassification.from_pretrained(XLMR, num_labels=len(labels)).to(dev)
    y = torch.tensor([labels.index(c) for c in tr[CAT_COL]])
    counts = torch.bincount(y, minlength=len(labels)).float().clamp(min=1)
    weight = (counts.sum() / (len(labels) * counts)).to(dev)  # rarer class -> larger weight
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=0.01)
    steps = epochs * ((len(tr) + bs - 1) // bs)
    sched = get_linear_schedule_with_warmup(opt, int(0.1 * steps), steps)
    gen = torch.Generator().manual_seed(seed)
    best, best_state = -1, None
    for _ in range(epochs):
        model.train()
        order = torch.randperm(len(tr), generator=gen)
        for i in range(0, len(tr), bs):
            idx = order[i:i + bs]
            batch = tok(list(tr[Q_COL].iloc[idx.tolist()]), padding=True, truncation=True, max_length=64,
                        return_tensors="pt").to(dev)
            loss = F.cross_entropy(model(**batch).logits, y[idx].to(dev), weight=weight)
            loss.backward()
            opt.step()
            sched.step()
            opt.zero_grad()
        f1 = f1_score(va[CAT_COL], xlmr_predict(model, tok, list(va[Q_COL]), labels), average="macro")
        if f1 > best:
            best, best_state = f1, {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
    model.load_state_dict(best_state)
    return model, tok


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True, choices=["tfidf", "xlmr"])
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    tr, va, _ = load_split()
    labels = sorted(tr[CAT_COL].unique())
    path = MODELS / a.model
    path.mkdir(parents=True, exist_ok=True)
    if a.model == "tfidf":
        joblib.dump(fit_tfidf(tr, a.seed), path / "model.joblib")
    else:
        model, tok = fit_xlmr(tr, va, labels, a.seed)
        model.save_pretrained(path)
        tok.save_pretrained(path)
    (path / "labels.json").write_text(json.dumps(labels))
    print("saved", path)
