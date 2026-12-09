#shared settings and data loading
import sys
from pathlib import Path

import pandas as pd

DATA = Path("data")
OUT = Path("results/classification")
MODELS = Path("models/classifier")
QUESTIONS = DATA / "questions.csv"
MANIFEST = DATA / "split_manifest.csv"  # source_id -> cls_split (train / val / test)
SEEDS = [0, 1, 2]

# column names in data/questions.csv
Q_COL, CAT_COL, SRC_COL, AUTHOR_COL = "question", "intent", "document_id", "author"
SET_COL, SET_VALUE = "set_split", "class"
GROUP_COL = "group"

for d in (OUT, MODELS):
    d.mkdir(parents=True, exist_ok=True)


def read_questions():
    q = pd.read_csv(QUESTIONS, dtype=str).fillna("")
    q = q.apply(lambda c: c.str.strip())
    missing = [c for c in (Q_COL, CAT_COL, SRC_COL) if c not in q.columns]
    if missing:
        sys.exit(f"edit the column names at the top of common.py; missing {missing}; columns are {list(q.columns)}")
    q = q[q[CAT_COL] != ""]
    if SET_COL in q.columns:
        q = q[q[SET_COL].str.lower().str.contains(SET_VALUE)]
    return q.reset_index(drop=True)


def load_split():
    #train, val, test dataframes
    q = read_questions().merge(pd.read_csv(MANIFEST, dtype=str), on=SRC_COL, how="left")
    if q.cls_split.isna().any():
        sys.exit(f"no split for sources: {sorted(q[q.cls_split.isna()][SRC_COL].unique())}")
    return tuple(q[q.cls_split == s].reset_index(drop=True) for s in ("train", "val", "test"))
