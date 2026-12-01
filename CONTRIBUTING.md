# Team workflow
Use Colab for experiments and GitHub Desktop for checkpoint uploads. Clone the private repo after accepting the invitation. In Desktop choose your branch, Fetch origin / Pull origin, copy tested files into the local repository, enter a commit summary, Commit, Push origin. Open a pull request into main when ready; Anika coordinates review and integration. Do not edit another owner's files without agreement. Never commit tokens, private data or material without reuse rights.

| Owner | Branch | Paths |
|---|---|---|
| Daria | daria-data-classification | data/, src/classification/, notebooks/Daria.ipynb, results/classification/ |
| Kevser | kevser-retrieval | src/retrieval/, notebooks/Kevser.ipynb, results/retrieval/ |
| Anika | anika-app-deployment | src/app/, notebooks/Anika.ipynb, results/answering/, results/deployment/ |

Everyone contributes their own results and documentation, commits at handoffs and records actual contribution. Colab notebooks can be downloaded as .ipynb and placed in notebooks/; export reusable functions into .py modules. Do not put credentials in notebooks. Use the shared sheet to write questions; Daria exports finalized CSVs. Keep held-out labels out of tuning and model-selection code.

Handoffs (recommended Dec 11 presentation): first 5 sources Dec 1 evening; all sources Dec 3 18:00; clean corpus Dec 4 noon; questions Dec 4 18:00; reviewed split Dec 5 noon; classifier and index plus tuning scores Dec 7 18:00; freeze before final evaluation Dec 8; documentation/video Dec 10; fresh-clone check and rehearsal Dec 11 morning. Dec 4 accelerated option follows shared plan and needs instructor confirmation.
