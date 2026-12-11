import argparse,json,re,time,unicodedata
from pathlib import Path
import pandas as pd
from .inference import Retrieval

def norm(s): return ' '.join(unicodedata.normalize('NFKC',str(s)).casefold().split())
def evaluate(file,split):
    q=pd.read_csv(file).fillna(''); q=q[q.set_split.isin([split,'retrieval_'+split])]; assert len(q)==30, f'Expected 30 {split} rows, got {len(q)}'
    answer=q.type!='unanswerable'; assert answer.sum()==25 and (~answer).sum()==5, 'Expected 25 answerable and 5 unanswerable'; assert q.loc[answer,'gold_evidence'].str.strip().ne('').all(); assert q.loc[answer,'document_id'].str.strip().ne('').all(); assert q.loc[~answer,'gold_evidence'].eq('NONE').all()
    out=Path('results/retrieval'); out.mkdir(parents=True,exist_ok=True)
    if split=='final' and (out/'final_metrics.csv').exists(): raise RuntimeError('Final already evaluated')
    if split=='final': assert Path('models/retrieval/selected.json').exists(), 'Freeze configuration first'
    from sentence_transformers import SentenceTransformer
    from .build_index import MODEL
    model=SentenceTransformer(MODEL,device='cpu'); metrics=[]; details=[]
    for strategy in ['fixed','section']:
        for variant in ['raw','lower','stem','dense']:
            r=Retrieval(strategy,variant,model=model); ranks=[]; times=[]
            for row in q.itertuples():
                gold=norm(row.gold_evidence); valid=row.type!='unanswerable'; mapped=valid and any(d==row.document_id and gold in norm(t) for d,t in zip(r.c.document_id,r.c.text))
                t=time.perf_counter(); hits=r.search(row.question,len(r.c)); times.append(time.perf_counter()-t)
                rank=next((i for i,h in enumerate(hits,1) if valid and h.passage.document_id==row.document_id and gold in norm(h.passage.text)),0)
                if valid: ranks.append(rank)
                details.append(dict(question_id=row.question_id,strategy=strategy,variant=variant,type=row.type,gold_mapped=mapped,rank=rank,top_score=hits[0].score,top_document=hits[0].passage.document_id,top_text=hits[0].passage.text))
            n=len(ranks); metrics.append(dict(strategy=strategy,variant=variant,n=n,chunks=len(r.c),recall1=sum(0<x<=1 for x in ranks)/n,recall3=sum(0<x<=3 for x in ranks)/n,recall5=sum(0<x<=5 for x in ranks)/n,mrr=sum(1/x for x in ranks if x)/n,seconds=sum(times)))
    pd.DataFrame(details).to_csv(out/f'{split}_details.csv',index=False); pd.DataFrame(metrics).to_csv(out/f'{split}_metrics.csv',index=False); print(pd.DataFrame(metrics).to_string(index=False))
if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('file'); p.add_argument('split',choices=['tuning','final']); a=p.parse_args(); evaluate(a.file,a.split)
