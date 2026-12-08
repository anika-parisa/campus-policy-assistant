import random
import sys

import pandas as pd

from cls_common import CAT_COL, MANIFEST, OUT, SRC_COL, read_questions

# usage: python make_split.py [questions per val/test split]; default 30 for the full 190 questions
TARGET = int(sys.argv[1]) if len(sys.argv) > 1 else 30
MIN_PER_CLASS = min(3, TARGET // 6)

q = read_questions()
if (q[SRC_COL] == "").any():
    raise SystemExit(f"{(q[SRC_COL] == '').sum()} classification questions have no {SRC_COL}; map them to a document first")
sizes = q.groupby(SRC_COL).size().to_dict()


def assign(seed):
    docs = list(sizes)
    random.Random(seed).shuffle(docs)
    n, out = {"test": 0, "val": 0}, {}
    for d in docs:
        for s in ("test", "val"):  # fill test first, then val, the rest is train
            if n[s] < TARGET:
                out[d] = s
                n[s] += sizes[d]
                break
        else:
            out[d] = "train"
    return out


def cost(split):
    counts = pd.crosstab(q[CAT_COL], q[SRC_COL].map(split))
    n = counts.sum()
    missing = sum(max(0, MIN_PER_CLASS - counts.get(s, pd.Series(0, index=counts.index)).get(c, 0))
                  for s in ("val", "test") for c in counts.index)
    return abs(n.get("val", 0) - TARGET) + abs(n.get("test", 0) - TARGET) + 20 * missing


best = min((assign(s) for s in range(3000)), key=cost)
pd.DataFrame({SRC_COL: list(best), "cls_split": list(best.values())}).to_csv(MANIFEST, index=False)
table = pd.crosstab(q[CAT_COL], q[SRC_COL].map(best))[["train", "val", "test"]]
table.loc["TOTAL"] = table.sum()
table.to_csv(OUT / "split_counts.csv")
print(table)