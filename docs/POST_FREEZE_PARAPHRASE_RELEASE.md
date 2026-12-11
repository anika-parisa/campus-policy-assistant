# Post-freeze application update: paraphrase support and user-facing questions

The original main-branch frozen 30-case academic evaluation is **not modified**.
The production branch contains a **separate post-evaluation** version of
`src/app/service.py` and `src/app/frontend.py`. Do not attribute the
previous 12/30 (40%) outcome to this revised application.

## Changes

- Added `src/app/paraphrase.py` with a conservative set of common
  everyday-to-policy synonyms: accommodation/dorm, resit/retake,
  cost/price, online/remote, scholarships/bursaries and similar wording.
- BM25 retrieves the original question first, then adds a supplementary
  query-expanded candidate list without replacing the original ranking.
- Normalized overlapping evidence terms for lexical sentence matching.
  Synonym expansion **is not entailment verification**; mismatching
  sentences must still be refused.
- Questions requesting a price need an amount or explicit no-charge
  statement; yes/no questions need explicit language that supports
  permission, prohibition, requirement or availability.
- Suggestions are now 14 natural questions mixing short/long formats.
  They are illustrative, **not guaranteed pre-validated answers**.
- Removed small development/fine-tuning text near the search button.
- Kept cited verbatim excerpts and source offsets.

## Validation and scope

The experimental branch `feature/paraphrase-and-evidence-safety` passed
existing integration tests and `tests/test_paraphrase_safe.py` using
synthetic paraphrase and negative fixtures without opening the protected
held-out final questions. The deployment build runs the same tests.

This improves coverage for specific known paraphrases, not open-ended
semantic equivalence. There is **no claim of 100% correctness** for
answerable questions or perfect refusal of unanswerable questions.

## Next academic steps

Review natural paraphrase questions on a newly prepared, independently
rated test set; separately track retrieval recall, supported-answer accuracy,
false-answer rates, and incorrect refusals. For strong multilingual and
unseen paraphrase coverage, compare semantic embedding retrieval/reranking
against this lexical baseline on development data, then evaluate on an
unseen final set.

Original official snapshot and report: `main`, freeze manifest
`models/answering/frozen_baseline.json`.
