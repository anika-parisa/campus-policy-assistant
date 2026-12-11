# Optional answer wording experiment (Anika)

This experiment is **not part of the required extractive baseline**.
The approved project plan states the system should use extractive answers,
and separately lists generative alternatives as optional. Preserve
Daria's classifier, Kevser's BM25 retrieval interface, Anika's extractive
answer and refusal decision, citations, baseline metrics and final evaluation.

## Why this experiment is separate

The experimental FLAN-T5-small model attempts to reword **only an already
selected extractive sentence**. It **does not** generate a new policy
from scratch or override a refusal. It cannot solve missing retrieval
evidence. The source extract and its citation remain authoritative;
generated wording is separately tagged and needs human verification.

## Install and try in Colab

After running the standard notebook and restoring the classifier/retrieval:

```bash
pip install -r requirements-optional-generation.txt
```

Then run:

```python
from src.app.optional_generation import optional_grounded_answer
result = optional_grounded_answer("How do I apply for student housing?")
print("Baseline:", result["answer"] or result["refusal_message"])
print("Optional wording:", result.get("optional_generated_text", "(no paraphrase)"))
print("Source:", result.get("citation"))
```

First use downloads public model weights. CPU inference may be slow and
consume significant memory; the Render production service does not install
or enable the optional generator. No provider API key is required.

## Scientific safeguards

- Continue comparing the mandatory **extractive** system separately.
- Do not use any of the protected 30 `retrieval_final` questions for
  optional-model selection or tuning.
- Evaluate the optional generator on development questions, review all
  generated assertions and citations manually, and report it only as a
  separately labeled exploratory comparison.
- A paraphrase can still be wrong despite numeric safeguards. Never treat
  it as a verified university policy decision.

## Submission

Do not replace final extracts with the optional output. The required
30-answer manual rating must assess the frozen baseline. The optional
comparison can be discussed separately, only if time permits.
