import json,pickle
from pathlib import Path
import numpy as np
import pandas as pd
from src.common import Hit,Passage
from .build_index import tokenize,MODEL
class Retrieval:
    def __init__(self,strategy,variant,root='models/retrieval',model=None):
        root=Path(root); self.c=pd.read_csv(root/f'{strategy}.csv').fillna(''); self.variant=variant
        if variant=='dense':
            from sentence_transformers import SentenceTransformer
            self.model=model or SentenceTransformer(MODEL,device='cpu'); self.index=np.load(root/f'{strategy}_dense.npy')
        else: self.index=pickle.loads((root/f'{strategy}_{variant}.pkl').read_bytes())
    def search(self,question,k=5):
        scores=self.index@self.model.encode('query: '+question,normalize_embeddings=True) if self.variant=='dense' else self.index.get_scores(tokenize(question,self.variant))
        return [Hit(Passage(**{key:self.c.iloc[i][key] for key in ['passage_id','document_id','source_url','page_section','text']}),float(scores[i])) for i in np.argsort(-scores,kind='stable')[:k]]
_cached=None
def search(question,k=5):
    global _cached
    if _cached is None:
        config=json.loads(Path('models/retrieval/selected.json').read_text()); _cached=Retrieval(**config)
    return _cached.search(question,k)
