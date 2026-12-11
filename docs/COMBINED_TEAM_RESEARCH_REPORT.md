# Campus Policy Assistant (CPA) — Combined Team Research Report

**VILNIUS TECH · Text and Natural Language Processing · Group DIPfu-24 · 11 December 2026**

**Researchers:** Darya Trofimovich · Kevser Top · Anika Fairooj Parisa

**Resources:** [GitHub main branch](https://github.com/anika-parisa/campus-policy-assistant) · [Live application](https://campus-policy-assistant-anika.onrender.com/) · [Recorded demo](https://drive.google.com/file/d/1GQyTwmIs_3dv3mR9nJgadOsIZ43NPiBh/view?usp=sharing)

> **Research prototype.** Not an official VILNIUS TECH policy advisory service. All factual policy advice should be checked against the source document.

## Abstract

CPA implements explainable policy question answering by combining a six-class intent classifier, evidence retrieval over collected university policy texts, and an extractive answer/refusal service with FastAPI and Gradio. The source register contains 30 policy/public study documents and the joint 250-question dataset includes 190 classification cases and two 30-question retrieval subsets. Darya compared TF-IDF/logistic regression with multilingual XLM-R; Kevser tested eight retrieval configurations across two chunking schemes and four retrieval variants; Anika integrated the selected components, built the interface and evaluated the frozen extractive baseline. The selected fixed/stemmed BM25 retrieval achieved **Recall@3 = 0.64 and Recall@5 = 0.68** on 25 answerable final retrieval questions. AI-assisted evidence ratings on the 30-case frozen answering test recorded **7 supported answers, 5 correct refusals, 10 wrong or incomplete answers and 8 incorrect refusals (12/30 acceptable outcomes, 40.0%)**. Independent human sign-off remains outstanding.

## 1. Research goal and architecture

The project asks whether university policy questions can be classified, matched with official evidence, and answered transparently without free-form unsupported generation. The pipeline is:

```mermaid
flowchart LR
 A[Official university policies] --> B[Indexed passages]
 Q[Student question] --> C[Intent classifier]
 Q --> D[BM25 retrieval]
 B --> D
 C --> E[Response metadata]
 D --> F[Evidence and answer selection]
 F --> G{Adequate support?}
 G -->|Yes| H[Verbatim extract and citation]
 G -->|No| I[Refusal]
 H --> J[FastAPI and Gradio]
 I --> J
 E --> J
```

The predicted category is surfaced in the response but **does not automatically constrain the BM25 index**. The official baseline remains extractive; optional generation experiments are excluded from final scoring.

## 2. Researcher roles and evidence

| Contributor | Main responsibility | Files |
|---|---|---|
| **Darya Trofimovich** | Source collection and text cleaning, data/split design, 70 questions, TF-IDF and XLM-R classification/training/evaluation | `data/clean/`, `data/chunks_*.csv`, `src/classification/`, `results/classification/` |
| **Kevser Top** | 90 questions, fixed and section chunking, BM25 and multilingual E5 retrieval, indexed experiments, Recall/MRR and error analysis | `notebooks/Kevser.ipynb`, `src/retrieval/`, `results/retrieval/`, `team_artifacts/kevser/models/retrieval/` |
| **Anika Fairooj Parisa** | 90 questions, evidence-backed sentence selection and refusal, classifier/retriever integration, FastAPI, Gradio, Render, smoke tests, CPU timing, final answer review | `notebooks/Anika.ipynb`, `src/app/`, `results/answering/`, `results/deployment/` |

The repository preserves original teammate variants under `team_artifacts/` when files would otherwise overwrite the frozen integrated application. Individual work hours should be drawn from verified contribution logs, not inferred from code volume.

## 3. Dataset and evaluation splits

- **Sources:** 30 public university policy/study information files, keyed by `DOC-001` through `DOC-030`; metadata in `data/sources.csv`.
- **Questions:** 250 total: 70 Darya, 90 Kevser, 90 Anika. Classification questions: 190; retrieval tuning: 30; retrieval final: 30.
- **Classification:** train 127, validation 31, test 32; six intents: academic procedures, admissions, exams/grading, exchange/mobility, housing/dorms and tuition/fees.
- **Retrieval:** each 30-case set includes 25 answerable and five unanswerable cases; retrieval Recall@k and MRR use the 25 answerable cases.
- **Answer evaluation:** 30 frozen held-out questions, including five labeled unanswerable. Its metric is **not the same** as classification macro-F1 or retrieval Recall@k.

The question labels, source URLs and splits are versioned in `data/questions.csv`, `data/sources.csv` and `data/split_manifest.csv`.

## 4. Intent classification — Darya

Word 1–2 gram TF-IDF with class-balanced logistic regression was compared with XLM-R fine-tuning. Three seeds were recorded, with macro-F1 and per-class/confusion reports.

![Recorded classification macro-F1](figures/classification_macro_f1.svg)

| Model | Validation macro-F1 (31) | Final test macro-F1 (32) | Test standard deviation |
|---|---:|---:|---:|
| TF-IDF/logistic regression | 0.6405 | 0.5278 | 0.0000 |
| XLM-R | 0.5850 | 0.5794 | 0.0993 |

TF-IDF was better on recorded validation; XLM-R was higher on mean test macro-F1 with notable seed variation. Changing the selected baseline based solely on the locked final comparison would be inappropriate. The production integration uses Darya's saved TF-IDF classifier. Darya's evaluation contains per-class precision/recall, confusion matrices and split diagnostics in `results/classification/`.

## 5. Retrieval experiments — Kevser

Kevser assessed two chunk sizes (**516 fixed chunks**, **868 section chunks**) and four variants per chunking strategy: original BM25, lowercase BM25, stemmed BM25, and multilingual E5 dense retrieval.

![Eight retrieval configurations](figures/retrieval_recall3.svg)

| Selected **fixed/stemmed BM25** | Tuning (25 answerable) | Final (25 answerable) |
|---|---:|---:|
| Recall@1 | 0.64 | 0.48 |
| Recall@3 | 0.68 | 0.64 |
| Recall@5 | 0.68 | 0.68 |
| MRR | 0.6659 | 0.5804 |

Preprocessing raised fixed-size Recall@3 from 0.56 to 0.68 on tuning data. Section/dense obtained final Recall@3=0.72 and MRR=0.5993, but replacing the selected configuration based on final performance would create selection leakage. The reported failure analysis identifies wrong document/passage rankings and a gold-evidence mapping problem (D-059). The separately preserved gold-review sheets from Darya and Kevser require reconciliation before a definitive single agreement figure is claimed.

## 6. Answer selection, refusal and deployment — Anika

The application examines retrieved passage sentences, ranks candidate evidence using lexical overlap plus heuristics, retains citation/source identifiers, and responds with an extracted sentence or refusal. FastAPI exposes `GET /health` and `POST /ask`; Gradio displays questions, ranked source passages, evidence highlights and decision explanations. A tested Render deployment hosts the application. An optional generator is separate from the assessed extractive baseline.

![Frozen final answering results](figures/final_answer_outcomes.svg)

| Outcome | N | Share |
|---|---:|---:|
| Correct and source-supported extraction | 7 | 23.3% |
| Correct refusal | 5 | 16.7% |
| Wrong / incomplete extracted answer | 10 | 33.3% |
| Incorrect refusal of answerable question | 8 | 26.7% |
| **Acceptable outcome** | **12 / 30** | **40.0%** |

The system produced 17 extracted answers and 13 refusals. All five labeled unanswerable cases were refused, but eight answerable cases were also refused. **Provenance qualification:** rating labels were pre-filled through an AI-assisted evidence review and require independent human confirmation before being represented as human-reviewed academic ratings. The freeze manifest explicitly records `thresholds_validated=false`. The held-out answers must **not** be reused for threshold tuning.

A saved Render build measurement on 50 development cases reports **warm median CPU latency 2.54 ms**, Python 3.11.11. Earlier Colab timings differ; hardware and environment must be stated when comparing latency. Latency is not answer correctness.

## 7. Failure analysis and future improvements

1. **Incomplete factual extraction:** the selected sentence discusses the topic but omits an exact number, duration, entity or policy condition.
2. **Over-refusal:** eight answerable questions were refused despite available corpus evidence.
3. **Chunk-boundary / metadata failures:** answer context or amounts may appear in adjacent passages or `page_section` metadata instead of the extracted sentence.
4. **Weak semantic verification:** lexical overlap and BM25 ranking are not a calibrated measure of whether a passage entails the requested answer.
5. **Incorrect intent labels:** some questions are mislabeled, but these should be measured separately from passage retrieval because category predictions do not filter BM25.

**Planned post-final experiments:** preserve headings and adjacent chunks with source offsets; implement answer-type-aware numeric/entity/condition spans; strengthen evidence-support checking; tune refusal thresholds only on development questions; optionally rerank candidate passages; and create a **new independent held-out set** to evaluate the changed system. Retain the original 40.0% frozen score unmodified.

## 8. Reproducibility, limitations and academic disclosure

- **Application:** `app.py`, `src/app/`, `scripts/bootstrap_retrieval.py`, `requirements.txt`.
- **Data and results:** `data/`, `results/classification/`, `results/retrieval/`, `results/answering/`, `results/deployment/`.
- **Freeze:** `models/answering/frozen_baseline.json`; rating summary `results/answering/final_manual_summary.json`; detailed AI-assisted evidence register `results/answering/final_manual_rating_AI_assisted_review.csv`.
- **Team assets:** `team_artifacts/` preserves divergent historical source files and model/index assets. Do not substitute these variants into the active evaluated model without a new evaluation.
- **Limitations:** 30 final answer cases are small; corpus is a 2026 snapshot; source availability and corpus annotation affect evaluation; heuristic confidence has not been calibrated; full independent gold-review reconciliation and final human rating sign-off still need checking.
- **AI use disclosure:** AI tools assisted integration, report preparation, formatting and provisional evidence review. Each contributor remains responsible for confirming sources, describing AI use as required by university rules, and not claiming independent human ratings without such review.

## 9. Submission links

- **Full repository:** https://github.com/anika-parisa/campus-policy-assistant
- **Live application:** https://campus-policy-assistant-anika.onrender.com/
- **Demo recording:** https://drive.google.com/file/d/1GQyTwmIs_3dv3mR9nJgadOsIZ43NPiBh/view?usp=sharing
- **Classifier results:** [results/classification](../results/classification)
- **Retrieval results:** [results/retrieval](../results/retrieval)
- **Frozen answering summary:** [final_manual_summary.json](../results/answering/final_manual_summary.json)
- **Supporting final analysis:** [FINAL_HELDOUT_EVALUATION_2026-12-11.md](FINAL_HELDOUT_EVALUATION_2026-12-11.md)

*This is the repository-readable version of the combined team report. The editable Word/PDF version includes three corresponding charts and the same underlying source-backed metrics.*
