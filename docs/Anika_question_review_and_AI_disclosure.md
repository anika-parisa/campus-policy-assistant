# Question Dataset Contribution — Review and AI Use

**Date prepared:** 8–9 December 2026  
**Question dataset:** `data/questions_anika_DRAFT.csv`  
**Working branch:** `anika-questions-draft`  
**Shared dataset register:** https://docs.google.com/spreadsheets/d/1E0LIuN7AOtkBriUM89ilUM1CEzhtfcl76YZo9GmqNxo/edit#gid=1&range=A164:J253

## Scope and preparation

I prepared 90 candidate student questions: 70 for intent classification, 10 for retrieval tuning, and 10 for retrieval final evaluation. My question IDs (A-001–A-090) follow the shared register. The six intent classes are represented, and classification questions cover 28 source documents, with no more than five questions assigned to one document. The housing category has fewer candidates because the available source material addresses fewer distinct accommodation topics.

I compared the candidate questions against the question dataset already present in the repository and revised identifiable exact or similar-answer overlaps. A complete semantic deduplication check is still needed after the full team's question dataset is assembled.

For the retrieval evaluation candidates, I matched 16 supporting quotations against the cleaned document text and recorded their source IDs, available page/section references, and short proposed reference answers. Four candidate unanswerable questions have `NONE` as provisional gold evidence.

## Status and quality checks

- **Classification question draft:** available for independent review and source verification. No final author approval is represented here.
- **Answerable retrieval items:** 16 source-matched evidence excerpts; their final relevance and completeness still require independent review.
- **Candidate unanswerable items:** A-079, A-080, A-089 and A-090. I have not established through a systematic search of every document that no source supplies their answers. The `NONE` labels are provisional.
- **Specific source checks:** A-018 relies on the eligibility information in DOC-017; A-027 refers to an incomplete extracted definition in DOC-005; A-088 needs to preserve the additional eligibility conditions in DOC-009.
- **Evaluation split:** final test labels and gold passages should remain outside model development and threshold selection. Data and labels must be frozen before final evaluation.

## AI use declaration

I used **OpenAI ChatGPT (GPT-6)** on 8–9 December 2026 to assist with drafting question candidates, checking possible question overlaps, mapping questions to source documents, extracting passages for 16 retrieval items, preparing short proposed reference answers, and formatting the GitHub CSV and shared spreadsheet entries.

The candidate question text is AI-assisted and is not represented as fully human-authored. I am responsible for checking source accuracy, independently reviewing and editing the question wording, validating gold evidence and intent labels, and documenting any further AI use in my methodology and contribution record.

No experimental scores, training results or independent human-review decisions are claimed in this note.
