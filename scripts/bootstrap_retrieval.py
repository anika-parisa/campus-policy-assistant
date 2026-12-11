"""Restore trained classifier, indexed retrieval assets and test deployed application."""
from __future__ import annotations

import base64
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    from restore_retrieval import restore_retrieval
    restore_retrieval(ROOT)
    # Daria's trusted trained classifier is stored as base64 text so that
    # a GitHub text-only file update can reproduce the original binary model.
    classifier_dir = ROOT / "models" / "classifier" / "tfidf"
    classifier_b64 = classifier_dir / "model.joblib.b64"
    classifier_model = classifier_dir / "model.joblib"
    classifier_labels = classifier_dir / "labels.json"
    if not classifier_b64.is_file() or not classifier_labels.is_file():
        raise RuntimeError("Published classifier model/labels are unavailable.")
    data = base64.b64decode(classifier_b64.read_text(encoding="ascii").strip(), validate=True)
    classifier_model.write_bytes(data)
    if classifier_model.stat().st_size != len(data) or len(data) < 1000:
        raise RuntimeError("Classifier model restoration failed.")
    import sys
    sys.path.insert(0, str(ROOT))
    from src.classification.inference import predict
    sample = predict("How can I apply for student housing?")
    if not sample.category or sample.confidence is None or not 0 <= sample.confidence <= 1:
        raise RuntimeError("The classifier did not produce a valid category and score.")
    # Verify a real retrieval class, not the initial NotImplementedError scaffold.
    from src.retrieval.inference import Retrieval
    retrieved = Retrieval("fixed", "stem", root=str(ROOT / "models" / "retrieval")).search(
        "How do I apply for student housing?", k=5
    )
    if not retrieved or not any(hit.passage.text.strip() for hit in retrieved):
        raise RuntimeError("The live BM25 retriever returned no indexed evidence.")
    if not (ROOT / "data" / "sources.csv").read_text(encoding="utf-8").count("DOC-") >= 30:
        raise RuntimeError("Original source register was not restored.")
    print("Verified real BM25 search and source register (not scaffold).")
    print("Selected retrieval assets and trained classifier restored and verified.")
    # Reproducible, development-only calibration; never accesses held-out questions.
    from src.app.calibrate_refusal import main as calibrate_refusal
    calibration = calibrate_refusal()
    if calibration['calibration_split'] != 'retrieval_tuning':
        raise RuntimeError('Refusal calibration used a non-tuning split.')
    print("Refusal tuning complete; final manual evaluation remains pending.")
    # Record real CPU response times on 50 development questions.
    from src.app.benchmark import benchmark
    stats = benchmark(n=50)
    if stats['n'] < 50:
        raise RuntimeError('CPU latency benchmark did not complete.')
    import subprocess
    subprocess.check_call(
        [sys.executable, '-m', 'pytest', '-q',
         'tests/test_app_step2.py',
         'tests/test_integration.py',
         'tests/test_classifier_integration.py',
         'tests/test_refusal_integration.py',
         'tests/test_optional_generation.py',
         'tests/test_final_evaluation_guard.py',
         'tests/test_retrieval_restore_preserves_existing.py',
         'tests/test_final_ratings_synthetic.py',
         'tests/test_paraphrase_safe.py'],
        cwd=str(ROOT),
    )
    print('Integrated application and refusal regression tests passed.')



if __name__ == "__main__":
    main()
