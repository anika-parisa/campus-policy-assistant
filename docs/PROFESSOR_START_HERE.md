# Professor: start here — Campus Policy Assistant

**Course:** VILNIUS TECH, Text and Natural Language Processing  
**Group:** DIPfu-24  
**Authors:** Darya Trofimovich, Kevser Top, Anika Fairooj Parisa

## The five links to open

1. **[Combined academic report](COMBINED_TEAM_RESEARCH_REPORT.md)** — overall study, group contributions, three figures, tables, limitations and links.
2. **[Live Campus Policy Assistant](https://campus-policy-assistant-anika.onrender.com/)** — interactive browser demonstration. Render free hosting may cold-start.
3. **[Three-minute recorded demo / backup video](https://drive.google.com/file/d/1GQyTwmIs_3dv3mR9nJgadOsIZ43NPiBh/view?usp=sharing)** — Google Drive recording.
4. **[Main GitHub repository](https://github.com/anika-parisa/campus-policy-assistant/tree/main)** — versioned source and results; use `main`, not the original contributor branches.
5. **[Frozen final evaluation summary](../results/answering/final_manual_summary.json)** — 30-case answer/refusal evaluation. **12/30 acceptable outcomes** under AI-assisted ratings pending independent confirmation.

## Reproducibility / technical routes

| Goal | Open |
|---|---|
| Run application | [README](../README.md), [app.py](../app.py), [requirements.txt](../requirements.txt), [bootstrap script](../scripts/bootstrap_retrieval.py) |
| View Darya's classifier work | [Classification source](../src/classification/), [final macro-F1 and per-class outputs](../results/classification/) |
| View Kevser's retrieval work | [Retrieval source](../src/retrieval/), [notebook](../notebooks/Kevser.ipynb), [eight retrieval comparisons](../results/retrieval/final_metrics.csv) |
| View Anika's application | [Colab notebook](../notebooks/Anika.ipynb), [application modules](../src/app/), [test suite](../tests/) |
| Inspect dataset | [Question register](../data/questions.csv), [Source register](../data/sources.csv), [classification split](../data/split_manifest.csv) |
| Inspect frozen assessment | [Detailed AI-assisted ratings CSV](../results/answering/final_manual_rating_AI_assisted_review.csv), [rating summary](../results/answering/final_manual_summary.json), [freeze manifest](../models/answering/frozen_baseline.json) |
| Review limitations and improvements | [Frozen evaluation analysis](FINAL_HELDOUT_EVALUATION_2026-12-11.md) |

## What is not required to browse for the initial review

- `data/raw/`, `data/clean/` and `data/chunks_*.csv`: underlying corpus/preprocessing evidence, not primary report pages.
- `models/` and `assets/`: larger restored or encoded model/index artifacts used for reproduction.
- `team_artifacts/`: original divergent team files preserved for traceability during merge; do **not** substitute them as the active frozen model without re-evaluation.
- `results/*/confusion_*.csv`, `per_class_*.csv`, `tuning_details.csv`: supporting experiments; the report summarizes them.
- Old contributor branches and superseded pull requests: historical development references; main is the consolidated deliverable.

## Important status caveats

- The final 30-case rating cells were prefilled through an **AI-assisted evidence review**. Independent human sign-off is not proven. The frozen manifest says evidence-score thresholds are not formally validated.
- Separate teammate gold-review sheets were preserved but not consolidated into a definitive independent inter-rater agreement result.
- Never retune the frozen model on the protected 30-question test; new improvements require a new version and independent evaluation.
- **Original Colab handoff ZIP:** keep a copy on your computer and a second backup in private cloud storage. The report, summary, freeze manifest and detailed ratings are now versioned in GitHub; the original ZIP is an archival snapshot, not an additional file your professor must download unless requested.

### Presentation checklist

Submit the report PDF/DOCX, GitHub main link, live demo, video and slides. If the professor asks for raw experiments, show the directories in the reproducibility table, not a zip of every GitHub file.
