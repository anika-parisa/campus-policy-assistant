# Campus Policy Assistant

VILNIUS TECH | FMISB21501 — Text and Natural Language Processing

## Open the live prototype

**[Open the Campus Policy Assistant](https://campus-policy-assistant-anika.onrender.com)**

The pastel-teal, sage, cream and yellow Gradio interface is hosted on Render from the `anika-app-deployment` branch. This is a **research prototype**. A candidate sentence is extracted from real public university passages obtained through Kevser's updated fixed/stemmed BM25 index. A candidate answer is not a verified correct answer.

Daria's saved TF-IDF intent classifier is integrated alongside the selected BM25 retrieval index. The provisional source-evidence rule is under development; its held-out end-to-end final evaluation remains pending. The second classifier's final test results have not yet been verified. A visible academic disclaimer is included. This deployment is not official university advice. Free-tier hosting may become temporarily idle and require a cold start.

## V2 post-evaluation deployment (2026-12-11)

The app branch now implements additional vocabulary and phrase normalization,
a secondary concept-normalized BM25 index over the restored corpus, reciprocal
rank fusion, multiple verbatim evidence candidates, answer-type checks, and
28 sample questions. Source links are displayed for related documents even
when a requested claim cannot be supported. The original classifier and
selected retrieval assets remain unchanged. No paid API or neural semantic
model is required.

These post-evaluation changes are **not** the frozen baseline evaluated below.
The recorded 30-case results must not be attributed to V2. V2 requires its
own independent answer-quality assessment; lexical overlap does not establish
semantic correctness. Regression tests use synthetic examples and the build
runs the existing development-only diagnostics. The held-out labels are not
used for model selection.

## Finalization workflow (Colab)

The corrected [Anika Colab notebook](notebooks/Anika.ipynb) contains the
full evaluation workflow, including **disabled-by-default** steps for
human-approved baseline freezing, the **one-time** 30-question held-out
response export, manual ratings upload, final result summary and ZIP download.
It does not run the protected 30-question test on **Run all**.

Follow the [step-by-step final evaluation guide](docs/ANIKA_FINAL_EVALUATION_GUIDE.md).
The development-only recorded decision counts are **12/25 answerable extracts**
and **5/5 correctly refused unanswerable cases**, not accuracy estimates.
Do not freeze before reviewing the latest teammate branches and selected
retrieval assets. Keep the freeze/results files outside Colab, which uses
temporary runtime storage.

## Frozen 30-question outcome review (2026-12-11)

The exported frozen-baseline test contains **30 cases**, with **7
citation-supported extracts, 5 correct refusals, and 18 incorrect outcomes**
(10 wrong/incomplete extracts + 8 over-refusals). **12/30 = 40.0%**
acceptable decisions under the current review rubric; the proportion of
correct supported extracts alone is **7/30 = 23.3%**.

**Important review status:** These labels were prefilled through an
AI-assisted policy-evidence review and need independent human confirmation
before being represented as a blinded/manual academic evaluation. Results
were not used to retune the frozen baseline. The existing refusal
threshold was **not formally validated**.

- [Freeze manifest](models/answering/frozen_baseline.json)
- [Machine-readable final summary](results/answering/final_manual_summary.json)
- [Per-question rating and provenance register](results/answering/final_case_ratings_provenance.csv)
- [Held-out evaluation analysis and improvement roadmap](docs/FINAL_HELDOUT_EVALUATION_2026-12-11.md)
- [Anika Colab evaluation guide](docs/ANIKA_FINAL_EVALUATION_GUIDE.md)

**Merge status:** The application [pull request #2](https://github.com/anika-parisa/campus-policy-assistant/pull/2)
is a draft; Daria's [PR #1](https://github.com/anika-parisa/campus-policy-assistant/pull/1)
and Kevser's [PR #3](https://github.com/anika-parisa/campus-policy-assistant/pull/3)
require cross-branch reconciliation, integration tests, and frozen-build
traceability before the complete project should be merged into `main`.

## Required extractive baseline and current evaluation state

The official baseline preserves Daria's saved TF-IDF classifier, Kevser's
selected fixed/stem BM25 retrieval interface, Anika's source-backed sentence
extraction/refusal, FastAPI and Gradio. Classification and BM25 scores are **not**
probabilities that an answer is correct. The current heuristic sentence-overlap refusal
rule remains **provisional** and requires human verification.

Last confirmed development-only diagnostics (not final accuracy):
12 of 25 answerable tuning questions produced extracts; all 5 labelled
unanswerable tuning questions were refused. These are decision counts,
not independently verified correctness or source-support rates.
The held-out 30-question **end-to-end answer evaluation** has been exported
and AI-assisted ratings have been compiled; independent human sign-off remains outstanding. Kevser's separate final retrieval
experiment has been executed on her own retrieval branch; do not confuse those
two evaluations.

Development verification (no held-out questions):

```bash
python -m src.app.calibrate_refusal
python -m src.app.benchmark
python -m pytest -q
```

**After** integrating both teammates' reviewed branches, validating the
refusal trade-off on development questions, and obtaining human approval
of the frozen configuration, create the baseline fingerprint manifest.
This first command does not evaluate held-out questions:

```bash
python -m src.app.final_evaluation --freeze-baseline --attest-reviewed
```

Then run the protected end-to-end evaluation **once**:

```bash
python -m src.app.final_evaluation --confirm-freeze
```

The second command exports `results/answering/final_manual_rating_template.csv`.
Anika must independently review all 30 responses and evidence and record
**correct+supported**, **correct+unsupported**, **wrong**, or
**correctly refused**. Once all 30 ratings have been entered and saved, run
`python -m src.app.summarize_final_ratings` to create the final counts JSON.
Save the original output and manual counts.
Do not retune on the held-out results; do not commit a completed test until
the selected configuration is final. A freeze fingerprint check prevents
silent modifications to the baseline before that one-time export.

## Optional experimental generation (not part of baseline)

`src/app/optional_generation.py` implements a separate CPU-only
FLAN-T5-small wording experiment. It can reword **only an already accepted
cited extract**; it never replaces Daria's classifier, Kevser's retrieval,
Anika's refusal, or the baseline answer. It is not enabled on Render and
requires separate model dependencies. See
[optional generation instructions](docs/OPTIONAL_GENERATION.md).
The model's output still needs human review. The required 30 final ratings
must be for the original extractive baseline only.

## Application and source code

- [Anika integrated notebook](notebooks/Anika.ipynb) — extraction, API, interface, tuning-only threshold comparisons, CPU timing.
- [Application interface](src/app/frontend.py) — pages, robot artwork, pastel-teal/sage/cream CSS and interactions.
- [Application service](src/app/service.py) — retrieval, verbatim candidate extraction, tuned refusal decision and readiness.
- [Refusal tuning code](src/app/calibrate_refusal.py) — 30 development questions only; writes decision-trade-off CSVs.
- [CPU benchmark](src/app/benchmark.py) — 50 development questions, median latency and traceable runtime outputs.
- [FastAPI routes](src/app/api.py) — POST `/ask` and GET `/health`.
- [Deployment build script](scripts/bootstrap_retrieval.py) — restores the selected retrieval index and Daria's trusted trained classifier artifact. The binary classifier is checked in as base64 text for reproducible restoration.
- [Deployment guide](docs/DEPLOYMENT_GUIDE.md) and [integration notes](docs/Anika_integrated_prototype_README.md).
- [Shared plan](https://docs.google.com/document/d/1lk-k_SgChKMXgqDWSQXjzF7xtUSC6M-o2eHwzaa23Co/edit) and [working register](https://docs.google.com/spreadsheets/d/1E0LIuN7AOtkBriUM89ilUM1CEzhtfcl76YZo9GmqNxo/edit).

## Start from a clone

Python 3.11 is used. On the `anika-app-deployment` branch:

```bash
git clone --branch anika-app-deployment https://github.com/anika-parisa/campus-policy-assistant.git
cd campus-policy-assistant
python -m pip install -r requirements.txt
python scripts/bootstrap_retrieval.py
python -m pytest -q
python app.py
```

Open the local URL printed by Gradio. To inspect the API, use a separate terminal:

```bash
python -m uvicorn src.app.api:app --host 127.0.0.1 --port 8000
```

Then open `http://127.0.0.1:8000/docs`.

## Remaining academic tasks

Daria's saved TF-IDF classifier has been integrated and smoke-tested; the classification experiment results and second classifier still require final verification. Kevser's selected fixed/stem retrieval system and final retrieval metrics are available; she is completing residual gold-review documentation. A provisional answer/refusal rule has been tested on the 30 retrieval-tuning questions and still requires independent validation before freezing. The final held-out application evaluation and 30 manual answer ratings must occur only after the integrated system is frozen. The team's model/data cards, reproducibility checks, four-page report, CPU benchmark and three-minute backup recording must also be completed and documented.

## Contribution and AI-use disclosure

Daria: cleaned policy collection and intent classification. Kevser: retrieval experiments and error analysis. Anika: question drafting, source-backed question review, answer/refusal layer, application, integration, manual answer evaluation and demo. ChatGPT assisted with application implementation, notebook authoring and deployment configuration. All authored code, results and evidence must be verified by the team. No synthetic demonstration results should be represented as measured final findings.
