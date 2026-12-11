# Anika — completing the Campus Policy Assistant evaluation

This guide applies to the **required extractive baseline** on
`anika-app-deployment`. It does not evaluate the optional FLAN-T5 experiment.

## Current notebook state (saved in GitHub)

All original eight application cells have executed successfully in Colab,
including classifier loading, real BM25 retrieval, FastAPI, the 30-case
development diagnostic, the 50-case CPU benchmark, and Gradio startup.
Those checks **do not** constitute a completed held-out answer evaluation.
The recorded development decisions were 12/25 answerable extracts and 5/5
unanswerable refusals. The source-extract correctness of those 12 responses
was not independently rated.

## Where everything happens

- **Code and development checks:** [Anika.ipynb](../notebooks/Anika.ipynb),
  Steps 1–9, in **Google Colab**.
- **Pre-final approval:** same notebook, **Step 10** (freeze baseline).
- **Protected 30-question test:** same notebook, **Step 11** (one-time CSV export).
  This runs the actual extractive system **in code**, not by entering
  questions manually into the public Gradio app.
- **Independent human ratings:** downloadable CSV, edited in Excel or Sheets.
  Check the linked official document and the actual extracted response.
- **Upload ratings and summarize:** Colab Steps 12–13. A ZIP archive is
  downloaded for GitHub handoff. Do not lose the ZIP.
- **GitHub:** commit the evaluation CSV, summary JSON, original freeze record,
  and other development evidence to the application branch after review.
- **Final merge:** reconcile Daria/Kevser code and files, ensure the evaluated
  version is identifiable, run reproduction checks, then merge to `main`.

## Checklist before freezing

1. Confirm Daria's saved classifier, labels, and inference output.
2. Confirm Kevser's **selected fixed/stem** BM25 configuration and index,
   including the latest D-061/D-067 gold review and D-059 limitation.
   The three branches are still divergent; do not assume the app branch
   includes all teammate reports, annotations or gold-review corrections.
3. Review all development decisions from Step 9. **12/25 acceptance and 5/5
   refusals does not mean 12 correct answers.** Verify source support and
   decide whether to retain or revise the rule *before* opening the final set.
4. Save the selected software/model versions and public-source register.
5. Freeze only the final **extractive** baseline. No model or threshold
   selection using the 30 held-out questions.

## Running the notebook

Open [Anika.ipynb](../notebooks/Anika.ipynb) from GitHub in a **new Colab
tab** to load the latest version. Run Steps 1–9 in order. **Step 8 launches
Gradio and may remain active; that is normal.**

Steps 10–13 are disabled with `False` flags even under **Runtime → Run all**.
Enable and run one step at a time:

- Step 10: `FREEZE_BASELINE = True`. Download and retain
  `models/answering/frozen_baseline.json`.
- Step 11: `RUN_FINAL_EXPORT = True`. Download
  `results/answering/final_manual_rating_template.csv`. The held-out
  questions are only executed **here, after the freeze**.
- Offline: rate all 30 CSV rows, fill `human_rating` and `reviewer_notes`.
  Do not overwrite model output, IDs or citations.
- Step 12: `UPLOAD_RATED_CSV = True`, select that rated CSV.
- Step 13: `SUMMARIZE_AND_DOWNLOAD = True`. Download the ZIP; it contains the
  original frozen manifest, reviewed 30 questions, and summary counts.
- Upload the ZIP in the ChatGPT conversation if you want the GitHub
  connector to commit these exact outputs; GitHub does **not** automatically
  receive files generated in Colab.

**Do not rerun notebook Step 1 after freezing.** It checks for evaluation
artifacts and stops rather than deleting them. Keep copies outside Colab;
temporary Colab files may disappear when the session ends.

## Manual rating rubric

For the completed frozen baseline:

| Rating | When to use |
|---|---|
| `correct+supported` | Extracted answer is correct and directly supported by cited policy. |
| `correct+unsupported` | Extracted answer appears correct but cited evidence does not establish it. |
| `wrong` | Wrong extract **or an incorrect refusal** of an answerable question. |
| `correctly refused` | The question is genuinely unanswerable from available policy evidence, and the system refuses. |

A question that simply sounds plausible must not receive `correct+supported`
without source support. A citation URL and a BM25 score are not proof of
semantic correctness. Document uncertainty and disputed cases in
`reviewer_notes`.

## Generated files

- `results/answering/development_human_review.csv`
- `results/answering/evidence_first_tuning_diagnostics.csv`
- `models/answering/frozen_baseline.json`
- `results/answering/final_manual_rating_original.csv`
- `results/answering/final_manual_rating_template.csv` (completed human ratings)
- `results/answering/final_manual_summary.json`
- `results/deployment/cpu_latency.csv`
- `results/deployment/cpu_latency_summary.json`

The freeze and final output utilities enforce no automatic held-out scoring
during development. Their output is not published to GitHub until explicitly
committed.

## Merge boundary

Do not merge the branches solely because the application launches. The app
branch presently differs from `kevser-retrieval` and
`daria-data-classification`, with overlapping question, model and gold-review
files. **Preserve each teammate's source work and metrics.** Resolve these
shared-file differences against the evaluated baseline before merging to
`main`. If the integrated source/model differs, record that difference; do
not misrepresent a different build as the frozen evaluated version.
