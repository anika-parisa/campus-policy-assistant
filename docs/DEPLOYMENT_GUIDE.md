# Campus Policy Assistant — deployment guidance

## Current status

The updated retrieval index is included in the integrated project archive. The saved classification model is still required for a complete live classification feature. Evidence threshold calibration and final evaluation must be completed before the system is described as fully validated.

## Local run

1. Extract the complete project ZIP into a folder.
2. Open a terminal in that folder with Python 3.11.
3. Run `python -m pip install -r requirements.txt`.
4. Run `python -m pytest -q` (if pytest is installed and the tests are present).
5. Run `python app.py` and open the local Gradio URL shown in the terminal.
6. Separately, run `python -m uvicorn src.app.api:app --host 127.0.0.1 --port 8000` and open `http://127.0.0.1:8000/docs` to inspect the FastAPI endpoint.

## Permanent access

GitHub stores code but GitHub Pages cannot execute a Python/FastAPI/Gradio backend. An independent host is needed to let the professor open a working assistant directly from a browser.

To try Hugging Face Spaces:

1. Confirm publishing rights for the included public university texts and artifacts. Do not upload private materials or tokens.
2. Sign in at https://huggingface.co/. Check the account's eligibility and current compute plans at https://huggingface.co/docs/hub/spaces-overview. As of December 2026, Gradio/Docker compute Space creation is restricted by account tier; the CPU Basic runtime has no hourly price but generally requires a paid account to create a Space. Do not assume hosting is free.
3. Open https://huggingface.co/new-space, select **Gradio** when eligible, and choose a Space name.
4. Upload the reviewed project files, including `app.py`, `requirements.txt`, `src/`, `models/retrieval/`, `data/sources.csv`, and `questions_team.csv`. Use a valid Space README with the Gradio SDK metadata. Do not upload .gitignore-hidden or private assets accidentally.
5. Alternatively, in the extracted project directory, run `python -m pip install -U gradio` followed by `gradio deploy` and follow the account authorization prompts. A terminal is required for this method, not for the web upload method.
6. Verify the app page, sample answer, source links, unanswerable behavior, and mobile readability. Test the public URL in a private browser window.
7. Place that verified external URL in the GitHub repository README under a clear **Open live assistant** link. The GitHub link will then lead to the hosted app; it will not execute Python on GitHub itself.

Temporary `gradio.live` share URLs work only while the runtime is alive and may expire; they are not a permanent submission target.

## Final academic checks

Freeze retrieval and classifier artifacts after team consent; calibrate refusal threshold only on tuning data; test the final half once; rate all 30 answers, report CPU median latency for at least 50 questions, and complete reproducibility, report and video artifacts.