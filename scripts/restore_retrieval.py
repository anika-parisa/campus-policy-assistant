"""Restore the verified BM25 retrieval handoff from a separate repository asset."""
from __future__ import annotations

import base64
import io
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "assets" / "retrieval_handoff.zip.b64"

def restore_retrieval(root: Path = ROOT) -> None:
    root = Path(root).resolve()
    encoded = (root / "assets" / "retrieval_handoff.zip.b64").read_text(encoding="ascii").strip()
    with zipfile.ZipFile(io.BytesIO(base64.b64decode(encoded, validate=True))) as bundle:
        for member in bundle.infolist():
            target = (root / member.filename).resolve()
            if target != root and root not in target.parents:
                raise RuntimeError(f"Unsafe retrieval archive path: {member.filename}")
        # Never overwrite newer teammate-authored assets after branch integration.
        # The bundled archive is a fallback for missing artifacts only.
        restored = []
        preserved = []
        for member in bundle.infolist():
            target = (root / member.filename).resolve()
            if member.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            if target.is_file():
                preserved.append(member.filename)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with bundle.open(member, "r") as source, target.open("xb") as dest:
                import shutil
                shutil.copyfileobj(source, dest)
            restored.append(member.filename)
    expected = [
        "models/retrieval/selected.json",
        "models/retrieval/fixed.csv",
        "models/retrieval/fixed_stem.pkl",
        "src/retrieval/inference.py",
        "data/sources.csv",
        "questions_team.csv",
    ]
    missing = [p for p in expected if not (root / p).is_file()]
    if missing:
        raise RuntimeError(f"Retrieval assets missing after restoration: {missing}")
    print(f"Retrieval fallback restored {len(restored)} missing files; preserved {len(preserved)} existing files.")

if __name__ == "__main__":
    restore_retrieval()
