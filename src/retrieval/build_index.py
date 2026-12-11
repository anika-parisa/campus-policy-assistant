import re, pickle, time
from pathlib import Path
import numpy as np
import pandas as pd
from rank_bm25 import BM25Okapi
from nltk.stem import SnowballStemmer
from .chunking import chunk
MODEL='intfloat/multilingual-e5-small'
STEM=SnowballStemmer('english')
def tokenize(text,variant):
    tokens=re.findall(r'\b\w+\b',text if variant=='raw' else text.lower())
    return [STEM.stem(t) for t in tokens] if variant=='stem' else tokens

def build_index(data='data',out='models/retrieval'):
    from sentence_transformers import SentenceTransformer
    out=Path(out); out.mkdir(parents=True,exist_ok=True)
    p=pd.read_csv(Path(data)/'cleaned_passages.csv'); s=pd.read_csv(Path(data)/'sources.csv'); urls=dict(zip(s.docID,s.url.str.strip()))
    model=SentenceTransformer(MODEL)
    for strategy in ['fixed','section']:
        t=time.perf_counter(); c=chunk(p,strategy); c['source_url']=c.document_id.map(urls); c.to_csv(out/f'{strategy}.csv',index=False)
        for variant in ['raw','lower','stem']:
            b=BM25Okapi([tokenize(x,variant) for x in c.text]); (out/f'{strategy}_{variant}.pkl').write_bytes(pickle.dumps(b))
        emb=model.encode(['passage: '+x for x in c.text],normalize_embeddings=True,batch_size=32,show_progress_bar=True); np.save(out/f'{strategy}_dense.npy',emb)
        print(strategy,len(c),'build seconds',round(time.perf_counter()-t,2))
if __name__=='__main__': build_index()
