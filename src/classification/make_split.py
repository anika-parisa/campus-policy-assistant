import sys
import numpy as np
import pandas as pd

from cls_common import CAT_COL, GROUP_COL, MANIFEST, OUT, SRC_COL, read_questions
TARGET = int(sys.argv[1]) if len(sys.argv) > 1 else 30  # questions in each of val and test

q = read_questions()
if (q[SRC_COL] == "").any():
    raise SystemExit(f"{(q[SRC_COL] == '').sum()} classification questions have no {SRC_COL}")
counts = pd.crosstab(q[GROUP_COL], q[CAT_COL])  # rows: groups, columns: intents
groups, M = list(counts.index), counts.values
want = TARGET / M.shape[1]  # ideal questions per intent in val and in test
rng = np.random.default_rng(0)
best, best_cost = None, 1e9
for _ in range(20000):
    order = rng.permutation(len(groups))
    cum = np.cumsum(M[order].sum(1))
    t = np.searchsorted(cum, TARGET) + 1  # first t groups form the test set
    v = t + np.searchsorted(cum[t:] - cum[t - 1], TARGET) + 1  # next groups form val
    if v > len(groups):
        continue
    cost = np.abs(M[order[:t]].sum(0) - want).sum() + np.abs(M[order[t:v]].sum(0) - want).sum()
    if cost < best_cost:
        best, best_cost = (order[:t], order[t:v]), cost
split = {g: "train" for g in groups}
for idx, name in zip(best, ("test", "val")):
    for i in idx:
        split[groups[i]] = name
pd.DataFrame({GROUP_COL: list(split), "cls_split": list(split.values())}).to_csv(MANIFEST, index=False)
table = pd.crosstab(q[CAT_COL], q[GROUP_COL].map(split))[["train", "val", "test"]]
table.loc["TOTAL"] = table.sum()
table.to_csv(OUT / "split_counts.csv")
print(table)
