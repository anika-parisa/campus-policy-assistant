# Campus Policy Assistant

VILNIUS TECH | FMISB21501 — Text and Natural Language Processing

## Open the live prototype

**[Open the Campus Policy Assistant](https://campus-policy-assistant-anika.onrender.com)**

The pastel-teal, sage, cream and yellow Gradio interface is hosted on Render from the `anika-app-deployment` branch. This is a **research prototype**. A candidate sentence is extracted from real public university passages obtained through Kevser's updated fixed/stemmed BM25 index. A candidate answer is not a verified correct answer.

Daria's saved TF-IDF intent classifier is integrated alongside the selected BM25 retrieval index. A conservative answer/refusal rule has been selected using the 30 tuning questions; its held-out final evaluation remains pending. The second classifier's final test results have not yet been verified. A visible academic disclaimer is included. This deployment is not official university advice. Free-tier hosting may become temporarily idle and require a cold start.

## Refusal: what the application does itself

The model components return a **question category** (trained TF-IDF classifier) and **five document passages** (selected fixed/stem BM25 index). The application independently chooses a verbatim sentence from those passages, preserves character offsets and source links, and may **refuse** if no suitable sentence exists or if the selected sentence's retrieval score and query-term overlap fail the tuning-calibrated rule. The candidate is not a verified factual answer; classification confidence and BM25 scores are not correctness probabilities.

This development rule was selected using only **30 retrieval-tuning questions** (25 labelled answerable and five labelled unanswerable): **BM25 candidate score >= 18.5321 and sentence-term overlap >= 0.30**. It accepted **14/25 answerable** and refused **5/5 unanswerable** tuning questions. These are counts of answer/refusal decisions against labels, **not final answer accuracy or evidence support metrics**; 11 answerable questions were also refused.

The **Ask a question** dropdown automatically shows only unanswerable tuning questions that the currently integrated service actually refuses. These examples are intentionally outside the held-out final test. An example refusal does not establish that the policy information does not exist.

Reproduce the tuning results from a fresh clone after bootstrapping:

```bash
python -m src.app.calibrate_refusal
python -m src.app.benchmark
python -m pytest -q tests/test_app_step2.py tests/test_integration.py tests/test_classifier_integration.py tests/test_refusal_integration.py
```

The calibration writes `models/answering/refusal_tuning.json`, `results/answering/refusal_threshold_candidates.csv` and `results/answering/refusal_tuning_diagnostics.csv`. The real 50-question CPU benchmark writes `results/deployment/cpu_latency.csv` and a JSON summary. Both scripts use development data only. **Do not reselect thresholds after inspecting held-out final results.**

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

Daria's saved TF-IDF classifier has been integrated and smoke-tested; the classification experiment results and second classifier still require final verification. Kevser's selected fixed/stem retrieval system and final retrieval metrics are available; she is completing residual gold-review documentation. A refusal decision rule was calibrated on 30 retrieval-tuning questions only. The final held-out application evaluation and 30 manual answer ratings must occur only after the integrated system is frozen. The team's model/data cards, reproducibility checks, four-page report, CPU benchmark and three-minute backup recording must also be completed and documented.

## Contribution and AI-use disclosure

Daria: cleaned policy collection and intent classification. Kevser: retrieval experiments and error analysis. Anika: question drafting, source-backed question review, answer/refusal layer, application, integration, manual answer evaluation and demo. ChatGPT assisted with application implementation, notebook authoring and deployment configuration. All authored code, results and evidence must be verified by the team. No synthetic demonstration results should be represented as measured final findings.
