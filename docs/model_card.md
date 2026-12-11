# Model card

## Intent Classification — Daria

TODO Daria: both classifiers and results.

## Information Retrieval — Kevser

### Retrieval methods

Eight retrieval configurations were evaluated using two chunking strategies and four retrieval variants.

- Fixed-size chunking: 516 chunks.
- Section-based chunking: 868 chunks.
- BM25 with original text.
- BM25 with lowercase normalization.
- BM25 with lowercase normalization and stemming.
- Dense retrieval using multilingual E5 embeddings.

### Evaluation dataset

The combined dataset contains 250 questions:

- 190 classification questions.
- 30 retrieval tuning questions.
- 30 final retrieval questions.

Each retrieval split contains 20 standard, 5 paraphrased and 5 unanswerable questions. Retrieval ranking metrics were calculated on the 25 answerable questions in each split.

### Selected configuration

Fixed-size chunking with BM25 and stemming was selected based on its superior tuning performance.

### Evaluation results

| Metric | Tuning | Final |
|---|---:|---:|
| Recall@1 | 0.64 | 0.48 |
| Recall@3 | 0.68 | 0.64 |
| Recall@5 | 0.68 | 0.68 |
| MRR | 0.6659 | 0.5804 |

The selected configuration retrieved the expected evidence within the top five results for 68% of answerable questions in both evaluation splits.

Although section-based dense retrieval achieved better results on the final split for some metrics, the original configuration was retained to avoid selecting a model based on final test performance.

### Error analysis

Eight failure cases were identified for the selected configuration:

- Six incorrect top-document and poor-ranking cases.
- One correct-document but poor-passage-ranking case.
- One gold-evidence mapping failure.

The analysis was extended to 20 configuration-level failure cases by including additional failures from alternative retrieval variants.
### Measured development improvement

With fixed-size chunking unchanged, applying lowercase normalization and stemming to BM25 improved performance on the 25 answerable tuning questions.

| Metric | Original BM25 | Stemmed BM25 |
|---|---:|---:|
| Recall@1 | 0.56 | 0.64 |
| Recall@3 | 0.56 | 0.68 |
| Recall@5 | 0.60 | 0.68 |
| MRR | 0.5782 | 0.6659 |

Recall@3 improved by 12 percentage points, demonstrating the benefit of preprocessing for reducing lexical mismatch. This comparison is recorded in `results/retrieval/tuning_metrics.csv`.

### Limitations

Question D-059 was identified as a gold-evidence mapping failure during tuning. The expected evidence from DOC-009 could not be matched exactly within the indexed chunks. This case was retained as a retrieval failure to preserve the original evaluation results. The underlying cause may involve evidence annotation, text extraction or chunk boundaries.

BM25 depends on lexical overlap and may struggle with synonyms, paraphrased questions and differences between student language and formal university terminology. Chunk boundaries and gold-evidence mapping can also affect measured retrieval performance.

Retrieval scores alone do not guarantee that a question is answerable.

### Reproducibility

- Implementation: `src/retrieval/`
- Saved indexes: `models/retrieval/`
- Selected configuration: `models/retrieval/selected.json`
- Evaluation results: `results/retrieval/`
- Notebook: `notebooks/Kevser.ipynb`

## Answering and Deployment — Anika

TODO Anika: refusal, answer quality, CPU latency, limitations and disclaimer.
