# Campus Policy Assistant

VILNIUS TECH | FMISB21501 — Text and Natural Language Processing

## Open the live prototype

**[Open the Campus Policy Assistant](https://campus-policy-assistant-anika.onrender.com)**

The yellow-and-maroon Gradio interface is hosted on Render from the `anika-app-deployment` branch. This is a **research prototype**. A candidate sentence is extracted from real public university passages obtained through Kevser's updated fixed/stemmed BM25 index. A candidate answer is not a verified correct answer.

Daria's saved TF-IDF intent classifier is integrated alongside the selected BM25 retrieval index. The final refusal threshold and held-out evaluation remain pending. The second classifier's final test results have not yet been verified. A visible academic disclaimer is included. This deployment is not official university advice. Free-tier hosting may become temporarily idle and require a cold start.

## Application and source code

- [Anika integrated notebook](notebooks/Anika.ipynb) — extraction, API, interface, tuning-only threshold comparisons, CPU timing.
- [Application interface](src/app/frontend.py) — pages, robot artwork, yellow/maroon CSS and interactions.
- [Application service](src/app/service.py) — retrieval, evidence-backed extraction, refusal and readiness.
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

Daria's saved TF-IDF classifier has been integrated and smoke-tested; the classification experiment results and second classifier still require final verification. Kevser must confirm the corrected gold evidence mappings and freeze the selected retrieval configuration; a refusal threshold must be selected on tuning data; the final held-out evaluation and 30 manual answer ratings must occur only once after the freeze. The team's model/data cards, reproducibility checks, four-page report, CPU benchmark and three-minute backup recording must also be completed and documented.

## Contribution and AI-use disclosure

Daria: cleaned policy collection and intent classification. Kevser: retrieval experiments and error analysis. Anika: question drafting, source-backed question review, answer/refusal layer, application, integration, manual answer evaluation and demo. ChatGPT assisted with application implementation, notebook authoring and deployment configuration. All authored code, results and evidence must be verified by the team. No synthetic demonstration results should be represented as measured final findings.
