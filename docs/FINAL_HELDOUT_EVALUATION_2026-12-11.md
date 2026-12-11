# Frozen held-out answer evaluation — 11 December 2026

**System evaluated:** Campus Policy Assistant, required extractive baseline.
**Freeze time (UTC):** 2026-12-11 04:29:20.
**Freeze manifest:** [frozen_baseline.json](../../models/answering/frozen_baseline.json).
**Machine-readable summary:** [final_manual_summary.json](../../results/answering/final_manual_summary.json).

## Reported case ratings (30 questions)

| Outcome | Count | Fraction |
|---|---:|---:|
| Correct and citation-supported extracts | 7 | 23.3% |
| Correct refusals | 5 | 16.7% |
| Incorrect or incomplete extracted answers | 10 | 33.3% |
| Incorrect refusals of answerable questions | 8 | 26.7% |
| **Acceptable final decision** | **12** | **40.0%** |

The frozen system produced 17 extracts and 13 refusals.
Among 25 labeled answerable cases, **7/25 (28.0%)** were rated
correct and supported; among five labeled unanswerable cases,
**5/5** were refused. These are counts on a small, selected test set,
not generalized confidence bounds.

**Review provenance:** The ratings present in the handoff ZIP were
pre-populated using an AI-assisted evidence assessment. Reviewer notes
explicitly request independent confirmation before academic submission.
The file's `human_rating` field has been filled, but its name alone
does not establish that a separate independent human reviewed every
entry. These results should be called **AI-assisted evidence ratings,
pending independent reviewer confirmation** until that occurs.
Do not misrepresent these results as blinded/independent human ratings.

**Do not use the protected test to retune the frozen baseline.**
Any repair is a new post-test version; evaluate it with a new independent
test set or clearly separate development investigations from the original
final result.

## Failure analysis

- **Answer selection / completeness (10 errors):** Extraction picks
  a related passage rather than the precise requested fact (duration,
  tuition amount, eligibility details, procedure). Some answers start
  mid-sentence or stop before the relevant numerical value.
- **Over-refusal (8 errors):** Supporting policy passages exist in the
  fixed corpus, but the evidence-selection or acceptance rule rejects them.
- **Chunk and metadata boundaries:** A critical value or subject may
  appear in `page_section` rather than the answer passage's `text`.
  This occurs with architecture test duration, degree-awarding commission,
  and fee schedule / eligibility contexts.
- **Intent labels:** Misclassifications were observed (e.g. retake-exam
  question labeled housing_dorms), but the chosen BM25 retriever does not
  automatically constrain retrieval by predicted category. These label
  errors should be separately measured, not assumed to be the cause of
  every retrieval failure.
- **Reliability:** BM25 and sentence-overlap scores are not calibrated
  probabilities of answer correctness; the frozen manifest records
  `thresholds_validated=false`.

## Improvements — for a new post-final version

1. **Fix chunking and field provenance on development data:** reconstruct
   sentence context across adjacent passage boundaries and include
   headings in evidence candidates, while retaining source offsets.
2. **Target answer types:** prefer numeric spans for questions about
   fees/deadlines/duration, entities for committee/office questions,
   and conditions for eligibility questions.
3. **Strengthen evidence support checking:** test whether the extracted
   candidate actually entails the requested answer, not merely shares
   query terms. Keep refusals when support is absent.
4. **Separate retrieval from answering diagnostics:** report retrieval
   gold passage hit rate, answer span presence, evidence-supported accuracy,
   answerability refusal precision/recall, and CPU latency.
5. **Treat question paraphrases carefully:** English and Lithuanian
   vocabulary, synonyms, morphology and short queries need robust
   matching; evaluate candidate reranking only on development data.
6. **Create a fresh truly held-out test set** to assess any revised system.
   Never replace the frozen score above with post-test tuned metrics.

## Source and evaluation constraints

The reviewed policy corpus is a **2026 snapshot**. University web pages
may have different current tuition, schedule or administrative rules.
Preserve the frozen snapshot for reproducibility and separately document
updates to current rules.

The freeze hashes are tied to the exact original modules, registered
documents, restored classifier and BM25 index. A branch merge that alters
any of those dependencies must not claim to be exactly the build that
generated this evaluation.
