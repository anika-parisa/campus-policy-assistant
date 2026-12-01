# Campus Policy Assistant
Vilnius Tech | FMISB21501 — Text and Natural Language Processing

**Status: starter scaffold only.** No real dataset, trained models or scientific results yet.

## Start here
- [Team workflow](CONTRIBUTING.md)
- [Data format](data/README.md)
- [Shared plan](https://docs.google.com/document/d/1lk-k_SgChKMXgqDWSQXjzF7xtUSC6M-o2eHwzaa23Co/edit)
- [Working register](https://docs.google.com/spreadsheets/d/1E0LIuN7AOtkBriUM89ilUM1CEzhtfcl76YZo9GmqNxo/edit)

Daria: data and both intent classifiers. Kevser: retrieval and error analysis. Anika: answer/refusal layer, application, integration, manual ratings and demo.

## Run starter locally
Use Python 3.11. Clone with GitHub Desktop or:
```bash
git clone https://github.com/anika-parisa/campus-policy-assistant.git
cd campus-policy-assistant
python -m venv .venv
```
Activate .venv (Windows PowerShell: `.venv\Scripts\Activate.ps1`; macOS/Linux: `source .venv/bin/activate`).
```bash
python -m pip install -r requirements.txt
python -m pytest
python -m uvicorn src.app.api:app --host 127.0.0.1 --port 8000
```
Open http://127.0.0.1:8000/docs and try POST /ask. In another terminal run `python -m src.app.frontend`. Starter intentionally refuses every request; it is not a trained assistant. Model dependencies are provisional; install requirements-ml.txt when needed. Owners must record verified versions and exact indexing/training/evaluation commands here before final submission. Final CPU demo must use real saved models/indexes, not mock mode.

## Academic disclosure
ChatGPT assisted with initial repository scaffolding, shared interfaces, templates and instructions. Each member must document subsequent AI assistance, verify their work, author their own questions and make their own evidence/answer judgments. No fabricated results.
