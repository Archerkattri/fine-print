"""The comparator artifact must be auditable and structurally consistent.

The report's claims are all derived from the stored per-repetition values, so
this test pins the properties that make that possible: the arrays exist, the
summaries reproduce from them, the replay is anchored to the committed F1
artifact, and ModSel-CP's set really does contain the YK-baseline set (the
structural fact that makes its coverage at least as good).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "selection" / "modsel-comparison.json"
MARKDOWN = ROOT / "selection" / "MODSEL-COMPARISON.md"
ANCHOR = ROOT / "selection" / "repetitions.json"
PROTOCOLS = ("repo", "yk", "modsel")


@pytest.fixture(scope="module")
def payload():
    if not RESULTS.exists():
        pytest.skip("no comparator artifact present")
    return json.loads(RESULTS.read_text(encoding="utf-8"))


def test_every_protocol_stores_per_repetition_values(payload):
    reps = payload["reps"]
    for name, scenario in payload["scenarios"].items():
        for protocol in PROTOCOLS:
            block = scenario["procedures"][protocol]
            assert len(block["miscoverage_per_rep"]) == reps, (name, protocol)
            assert len(block["mean_width_per_rep"]) == reps, (name, protocol)
            assert all(0.0 <= v <= 1.0 for v in block["miscoverage_per_rep"])


def test_stored_summaries_reproduce_from_the_stored_values(payload):
    for name, scenario in payload["scenarios"].items():
        for protocol in PROTOCOLS:
            block = scenario["procedures"][protocol]
            mis = np.asarray(block["miscoverage_per_rep"], dtype=float)
            wid = np.asarray(block["mean_width_per_rep"], dtype=float)
            assert mis.mean() == pytest.approx(
                block["mean_miscoverage"], abs=1e-6), (name, protocol)
            assert wid.mean() == pytest.approx(
                block["mean_width"], abs=1e-9), (name, protocol)


def test_replay_is_anchored_to_the_committed_f1_artifact(payload):
    assert payload["anchor_ok"] is True
    committed = json.loads(ANCHOR.read_text(encoding="utf-8"))
    stored = {s["scenario"]: s for s in committed["scenarios"]}
    for name, scenario in payload["scenarios"].items():
        assert (scenario["procedures"]["repo"]["miscoverage_per_rep"]
                == stored[name]["miscoverage_per_rep"]), name


def test_modsel_set_contains_the_yk_set(payload):
    """C's set is a union that includes the winner's interval, so its
    coverage cannot be worse and its width cannot be smaller, per draw."""
    for name, scenario in payload["scenarios"].items():
        yk = scenario["procedures"]["yk"]
        ms = scenario["procedures"]["modsel"]
        assert all(m <= y + 1e-6 for m, y in zip(
            ms["miscoverage_per_rep"], yk["miscoverage_per_rep"])), name
        assert all(m >= y - 1e-9 for m, y in zip(
            ms["mean_width_per_rep"], yk["mean_width_per_rep"])), name


def test_markdown_is_exactly_the_render_of_the_json(payload):
    sys.path.insert(0, str(ROOT / "scripts"))
    import f1_modsel_comparison as module

    assert module.render(payload) == MARKDOWN.read_text(encoding="utf-8")
