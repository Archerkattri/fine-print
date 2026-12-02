"""Guards for the F1 robustness artifacts.

The robustness claims are only meaningful if the committed artifacts say what
the prose says, so these tests recompute the summary from the stored payloads,
require the rendered report to match it, and pin the key numbers.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import summarize_f1_robustness as rob  # noqa: E402


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_locked_run_is_byte_identical_to_the_acceptance_artifact():
    assert _sha(rob.LOCKED) == _sha(rob.ACCEPTANCE)
    assert _sha(rob.LOCKED) == (
        "873dfe57716cafb87b9dd326525b0114a337d019355c0e301258621c62fc9cfa")


def test_robustness_report_is_the_rendered_summary():
    summary = rob.summarize()
    assert summary["run_a"]["identical"] is True
    assert summary["run_a"]["n_differences"] == 0
    assert summary["run_a"]["locked_bound"] == pytest.approx(0.101575)
    assert summary["run_b"]["seed_base"] == 20270101
    assert summary["run_b"]["bound"] == pytest.approx(0.101075)
    assert summary["run_b"]["exceeds_limit"] is False
    assert rob.OUT_MD.read_text(encoding="utf-8") == rob.render(summary) + "\n"


def test_committed_summary_matches_the_recomputation():
    stored = json.loads(rob.OUT_JSON.read_text(encoding="utf-8"))
    fresh = json.loads(json.dumps(rob.summarize(), sort_keys=True))
    assert stored == fresh


def test_scenario_shifts_are_small_in_standard_errors():
    summary = rob.summarize()
    for row in summary["run_b"]["scenario_shifts"].values():
        assert abs(row["delta_over_se"]) < 3.0


def test_render_only_reproduces_the_acceptance_report():
    import run_repetitions as rr

    payload = json.loads(
        (ROOT / "selection" / "repetitions.json").read_text(encoding="utf-8"))
    text = rr.render_report(
        payload, payload["scenarios"], payload["seed_base"],
        payload["simultaneous_upper_95"], "acceptance")
    assert text == (ROOT / "selection" / "REPETITIONS.md").read_text(
        encoding="utf-8")


def test_winners_render_in_candidate_order_after_a_json_round_trip():
    import run_repetitions as rr

    counts = {"ridge": 1, "linear": 2, "rf": 3}
    assert rr.format_winners(json.loads(json.dumps(counts))) == (
        "{'linear': 2, 'ridge': 1, 'rf': 3}")
