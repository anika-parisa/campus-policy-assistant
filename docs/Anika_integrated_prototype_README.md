# Campus Policy Assistant — integrated application draft

**Status:** development integration, not final evaluation. The retrieval assets in this handoff were supplied by Kevser. Saved classifier weights must be supplied by Daria and final refusal threshold must be selected using the tuning split before the final 30-question test.

## Run locally (Python 3.11)

```bash
python -m pip install -r requirements.txt
python -m pytest -q
python -m uvicorn src.app.api:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000/docs`. In another terminal:

```bash
python app.py
```

## Repository structure

- `src/app/service.py`: actual retrieval, extractive answer selection and refusal; classifier guarded until weights provided.
- `src/app/api.py`: `/ask` and `/health`.
- `src/app/frontend.py`: yellow/maroon interactive Gradio interface. **Edit `CSS`, `ROBOT` and `build_app()` here to change presentation.**
- `models/retrieval`: updated fixed/stemmed BM25 index, source passages and results from Kevser's updated handoff.
- `questions_team.csv`: sample questions from team handoff; UI selects only development/classification questions.

## Evidence and academic integrity

- A matching extracted sentence is a **candidate**, not established correctness. The refusal threshold has not yet been calibrated. Do not describe the prototype as a fully verified final answer system.
- `CAMPUS_REFUSAL_THRESHOLD` may be set **only after measured calibration on the tuning half**. BM25 scores are not probabilities.
- Do not use the final evaluation half to tune the method, score threshold or examples.
- Source references open original document URLs when present.
- Data and original policy texts belong to their respective authors; check reuse rights before public deployment.
- AI coding assistance used in the integration draft must be disclosed in the team's README and contribution log.

## Model handoff / pending work

A complete classifier requires `src/classification/inference.py`, its dependencies and saved `models/classifier/tfidf/model.joblib` and `labels.json`, verified with Daria. The retrieval setup should be frozen after Kevser confirms the corrected gold labels. The final held-out evaluation must be conducted only after that freeze.