"""Safeguard tests. Never access protected final questions or execute export."""
from pathlib import Path
import pytest
from src.app import final_evaluation

def test_missing_freeze_blocks_protected_export(monkeypatch, tmp_path):
    monkeypatch.setattr(final_evaluation, "FREEZE_PATH", tmp_path / "not_frozen.json")
    with pytest.raises(RuntimeError, match="No frozen baseline"):
        final_evaluation._check_frozen_baseline()

def test_freeze_requires_explicit_human_attestation():
    with pytest.raises(PermissionError, match="attest"):
        final_evaluation.freeze_baseline(confirm_reviewed=False)
