# Anika question contribution - review and AI-use record

**Date:** 2026-12-08
**Branch:** `anika-questions-draft`
**File:** `data/questions_anika_DRAFT.csv`
**Shared register:** https://docs.google.com/spreadsheets/d/1E0LIuN7AOtkBriUM89ilUM1CEzhtfcl76YZo9GmqNxo/edit#gid=1&range=A164:J253

## Scope and status

- 70 classification candidate questions; 10 retrieval tuning; 10 retrieval final.
- IDs A-001 through A-090 match the *Questions - All* tab's reserved Anika rows.
- 6 category labels and 28 separate DOC IDs in the **classification** portion.
- At most 5 Anika classification questions per DOC ID; housing is deliberately only 6 questions because sources are limited.
- The 16 answerable retrieval questions have exact evidence spans found in Daria's cleaned sources plus draft short reference answers in the `notes` field. Four unanswerable items have provisional `NONE` gold.
- Similar-answer questions identified in Daria's 70-question file were rewritten/replaced, but the absence of all semantic duplication across present and future contributors is **not guaranteed**. Review corpus and forthcoming Kevser questions before freezing.

## Remaining high-priority review

1. **A-079, A-080, A-089, A-090**: verify the entire corpus does not support an answer; `NONE` is provisional, not proven.
2. **A-018 (DOC-017)**: confirm relevance of the LAMA-BPO general state-funded eligibility document to the intended VILNIUS TECH question.
3. **A-027 (DOC-005)**: cleaned source text truncates the interim-assessment definition; confirm the complete original assessment PDF before accepting.
4. **A-088 (DOC-009)**: early-admission discount has additional eligibility conditions; the 6.00 competition score is necessary for specified fields, not sufficient alone.
5. The remaining classification questions were source-linked but **not independently adjudicated one by one**. A human contributor must check that every question is answerable from its DOC ID and rewrite/approve personal authored wording.
6. Cross-check final 90 with Kevser's questions after she uploads them and resolve Daria's review comments.

## Team-level issues to resolve with Daria

- Dataset README expects **20 ordinary / 5 paraphrased / 5 unanswerable** per 30-question retrieval half. The currently prefilled shared register's member-specific types instead add to **21/5/4**. Align with the team before freezing; do not alter another contributor's assigned rows independently.
- Daria's original questions are concentrated in DOC-012 (8 housing questions), DOC-029 (9 fee questions), and DOC-005. Source-document grouping means these documents must not leak between classification train, validation and test splits.
- The shared sheet is the collaborative question-entry source; Daria exports the final canonical `data/questions.csv` and controls source-grouped splits. Do not copy draft questions straight into held-out evaluation or train a classifier against unreviewed questions.

## AI use disclosure

AI tool: **OpenAI ChatGPT (GPT-6)**. Date used: **2026-12-08**.
AI-assisted sections: candidate question phrasing A-001–A-090; overlap screening against Daria's existing questions; candidate DOC-ID mapping; 16 exact retrieval evidence-excerpt matches and draft reference-answer summaries; CSV formatting and the shared-register update; this review document.

The AI-assisted question text is not claimed to be fully human-authored. The contributing student must read the source, make and document independent authoring decisions, verify source/gold labels, and disclose any further AI assistance in the final submission's methodology/AI-use note. No model evaluation results or human-review agreement have been fabricated.
