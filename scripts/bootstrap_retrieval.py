"""Restore the selected retrieval handoff embedded in the research notebook.

Assets were packed into the notebook so that the deployment reproduces the
selected BM25 index without reading the final evaluation split.
"""
from __future__ import annotations

import ast
import base64
import io
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK = ROOT / "notebooks" / "Anika.ipynb"


def main() -> None:
    nb = json.loads(NOTEBOOK.read_text(encoding="utf-8"))
    embedded = None
    for cell in nb.get("cells", []):
        source = cell.get("source", "")
        source = "".join(source) if isinstance(source, list) else source
        if "ARCHIVE_BASE64" not in source:
            continue
        tree = ast.parse(source)
        for node in tree.body:
            if isinstance(node, ast.Assign) and any(
                isinstance(target, ast.Name) and target.id == "ARCHIVE_BASE64"
                for target in node.targets
            ):
                embedded = ast.literal_eval(node.value)
                break
        if embedded is not None:
            break
    if not isinstance(embedded, str):
        raise RuntimeError("Selected retrieval assets were not found in the notebook.")
    with zipfile.ZipFile(io.BytesIO(base64.b64decode(embedded, validate=True))) as bundle:
        for member in bundle.namelist():
            target = (ROOT / member).resolve()
            if ROOT not in target.parents and target != ROOT:
                raise RuntimeError("Unexpected retrieval archive path")
        bundle.extractall(ROOT)
    expected = [
        "models/retrieval/selected.json", "models/retrieval/fixed.csv",
        "models/retrieval/fixed_stem.pkl", "src/retrieval/inference.py",
        "data/sources.csv", "questions_team.csv",
    ]
    missing = [path for path in expected if not (ROOT / path).is_file()]
    if missing:
        raise RuntimeError(f"Retrieval handoff incomplete: {missing}")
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
         'tests/test_refusal_integration.py'],
        cwd=str(ROOT),
    )
    print('Integrated application and refusal regression tests passed.')



if __name__ == "__main__":
    main()
