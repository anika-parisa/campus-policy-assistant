# Four-page report
1. Data and task (Daria)
2. Controlled retrieval and classifier experiments (Kevser, Daria)
3. Evaluation, failure analysis and deployment (all)
4. Conclusions and limitations (all; Anika assembles). Use actual results only.

## Retrieval experiments — Kevser

Eight retrieval configurations were evaluated using two chunking strategies and four retrieval variants. Fixed-size chunking produced 516 chunks, while section-based chunking produced 868 chunks. The retrieval methods included original-text BM25, lowercase BM25, stemmed BM25 and multilingual E5 dense retrieval.

### Final evaluation results

| Chunking | Variant | Recall@1 | Recall@3 | Recall@5 | MRR |
|---|---|---:|---:|---:|---:|
| Fixed | Raw | 0.40 | 0.56 | 0.64 | 0.5214 |
| Fixed | Lowercase | 0.48 | 0.60 | 0.64 | 0.5719 |
| Fixed | Stemmed | 0.48 | 0.64 | 0.68 | 0.5804 |
| Fixed | Dense | 0.40 | 0.52 | 0.72 | 0.5152 |
| Section | Raw | 0.40 | 0.56 | 0.68 | 0.5332 |
| Section | Lowercase | 0.44 | 0.60 | 0.72 | 0.5541 |
| Section | Stemmed | 0.44 | 0.64 | 0.68 | 0.5739 |
| Section | Dense | 0.48 | 0.72 | 0.72 | 0.5993 |

The final retrieval evaluation included 25 answerable questions. The selected configuration remains fixed-size chunking with stemmed BM25. Section-based dense retrieval achieved the highest final MRR, but the selected configuration was retained to avoid selecting a model based on final evaluation results.

### Error analysis and limitations

Twenty retrieval failure cases were categorized across configurations. The main issues were incorrect document ranking, incorrect passage ranking within relevant documents and gold evidence mapping failures.

Retrieval performance remains imperfect, meaning that relevant evidence may not always appear among the highest-ranked passages. This can affect downstream answer quality and highlights the importance of refusal mechanisms.
