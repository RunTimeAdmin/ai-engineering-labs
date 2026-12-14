import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


@pytest.fixture(autouse=True)
def offline(tmp_path, monkeypatch):
    """Every test runs offline, with its own cost log and gate state."""
    monkeypatch.setenv("LAB_FAKE", "1")
    import labkit.llm as llm
    monkeypatch.setattr(llm, "COST_LOG", tmp_path / "costs.csv")
    import p5_ir_crew.gate as gate
    monkeypatch.setattr(gate, "STATE", tmp_path / "gate-state.json")
    monkeypatch.chdir(tmp_path)
    yield
