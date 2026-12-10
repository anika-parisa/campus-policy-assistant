#--stage val is for tuning; --stage test runs once, at the end.
#summary, per-class precision/recall, confusion matrix and the three most frequent confusions.
import argparse
import time
from datetime import datetime

import numpy as np
import pandas as pd
from sklearn.metrics import classification_report, confusion_matrix, f1_score

from cls_common import CAT_COL, OUT, Q_COL, SEEDS, load_split
from train import fit_tfidf, fit_xlmr, xlmr_predict

ap = argparse.ArgumentParser()
ap.add_argument("--stage", required=True, choices=["val", "test"])
ap.add_argument("--models", default="tfidf,xlmr")
a = ap.parse_args()
lock = OUT / ".test_used"
if a.stage == "test" and lock.exists():
    raise SystemExit("test split already used once; do not run it again")

tr, va, te = load_split()
ev = va if a.stage == "val" else te
labels = sorted(tr[CAT_COL].unique())
log, summary = [], []
for name in a.models.split(","):
    true, pred, f1s = [], [], []
    for seed in SEEDS:
        t0 = time.time()
        if name == "tfidf":
            p = list(fit_tfidf(tr, seed).predict(ev[Q_COL]))
        else:
            model, tok = fit_xlmr(tr, va, labels, seed)
            p = xlmr_predict(model, tok, list(ev[Q_COL]), labels)
        f1 = f1_score(ev[CAT_COL], p, average="macro")
        f1s.append(f1)
        true += list(ev[CAT_COL])
        pred += p
        log.append(dict(time=datetime.now().isoformat(timespec="seconds"), task="classifier", model=name,
                        stage=a.stage, seed=seed, n=len(ev), macro_f1=round(f1, 4), seconds=round(time.time() - t0, 1)))
        print(name, "seed", seed, "macro-F1", round(f1, 3))
    summary.append(dict(model=name, stage=a.stage, n=len(ev), macro_f1_mean=round(np.mean(f1s), 4),
                        macro_f1_std=round(np.std(f1s), 4)))
    # per-class table and confusion matrix, pooled over the 3 seeds
    rep = classification_report(true, pred, labels=labels, output_dict=True, zero_division=0)
    pd.DataFrame(rep).T.to_csv(OUT / f"per_class_{name}_{a.stage}.csv")
    cm = confusion_matrix(true, pred, labels=labels)
    pd.DataFrame(cm, index=labels, columns=labels).to_csv(OUT / f"confusion_{name}_{a.stage}.csv")
    pairs = sorted(((cm[i, j], labels[i], labels[j]) for i in range(len(labels)) for j in range(len(labels))
                    if i != j and cm[i, j]), reverse=True)[:3]
    print(name, "most frequent confusions (count, true, predicted):", pairs)

pd.DataFrame(summary).to_csv(OUT / f"summary_{a.stage}.csv", index=False)
log_path = OUT.parent / "experiment_log.csv"
pd.DataFrame(log).to_csv(log_path, mode="a", header=not log_path.exists(), index=False)
print(pd.DataFrame(summary).to_string(index=False))
if a.stage == "test":
    lock.touch()
