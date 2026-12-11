"""Protect teammate-authored retrieval files from the notebook fallback archive."""
from pathlib import Path
import shutil

from scripts.restore_retrieval import restore_retrieval


def test_retrieval_restore_does_not_overwrite_teammate_file(tmp_path):
    root = Path(__file__).resolve().parents[1]
    archive = tmp_path / "assets" / "retrieval_handoff.zip.b64"
    archive.parent.mkdir(parents=True)
    shutil.copyfile(root / "assets" / "retrieval_handoff.zip.b64", archive)
    target = tmp_path / "src" / "retrieval" / "inference.py"
    target.parent.mkdir(parents=True)
    target.write_text("# Updated Kevser retrieval stays intact\n", encoding="utf-8")
    restore_retrieval(tmp_path)
    assert target.read_text(encoding="utf-8") == "# Updated Kevser retrieval stays intact\n"
    assert (tmp_path / "models" / "retrieval" / "selected.json").is_file()
