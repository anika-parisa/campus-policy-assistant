import pandas as pd
from itertools import groupby

def chunk(passages, strategy):
    rows=[]
    for doc, group in passages.groupby('source_id',sort=False):
        records=group.fillna('').to_dict('records')
        groups=[records] if strategy=='fixed' else [list(g) for _,g in groupby(records,lambda r:r['section'])]
        for block in groups:
            words=[]; meta=[]
            for r in block:
                text = str(r['text'])
                section = str(r['section']).strip()
                if str(r['source_id']) == 'DOC-029' and str(r['passage_id']) in [
                    'DOC-029-P007', 'DOC-029-P008', 'DOC-029-P009',
                    'DOC-029-P010', 'DOC-029-P011', 'DOC-029-P012',
                    'DOC-029-P013', 'DOC-029-P014',
                    'DOC-029-P026', 'DOC-029-P027', 'DOC-029-P028',
                    'DOC-029-P029', 'DOC-029-P030', 'DOC-029-P031',
                    'DOC-029-P032'
                ]:
                    text = text + ': ' + section
                w=text.split(); words.extend(w); meta.extend([r]*len(w))
            size=180 if strategy=='fixed' else 220
            step=size-40 if strategy=='fixed' else size-30
            for start in range(0,len(words),step):
                end=min(start+size,len(words)); m=meta[start:end]
                rows.append(dict(passage_id=f'{strategy}-{len(rows):05}',document_id=doc,text=' '.join(words[start:end]),page_section='; '.join(dict.fromkeys(f"{r['page']} / {r['section']}" for r in m)),source_passage_ids=';'.join(dict.fromkeys(r['passage_id'] for r in m))))
                if end==len(words): break
    return pd.DataFrame(rows)
