"""The F1 acceptance artifact must be auditable from itself.

The gate number is a simultaneous upper bound computed from per-repetition
miscoverage values. If those values are not stored, the bound cannot be
recomputed and the artifact is an assertion rather than evidence, so this test
pins the property that the JSON carries its own inputs.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "selection" / "repetitions.json"


@pytest.fixture(scope="module")
def payload():
    if not RESULTS.exists():
        pytest.skip("no acceptance artifact present")
    return json.loads(RESULTS.read_text(encoding="utf-8"))


def test_every_scenario_stores_its_per_repetition_values(payload):
    for scenario in payload["scenarios"]:
        values = scenario["miscoverage_per_rep"]
        assert len(values) == scenario["reps"], scenario["scenario"]
        assert all(0.0 <= v <= 1.0 for v in values), scenario["scenario"]


def test_stored_mean_reproduces_from_the_stored_values(payload):
    for scenario in payload["scenarios"]:
        values = np.asarray(scenario["miscoverage_per_rep"], dtype=float)
        assert values.mean() == pytest.approx(
            scenario["mean_miscoverage"], abs=1e-6), scenario["scenario"]


def test_stored_bound_is_reproducible_from_the_stored_values(payload):
    arrays = [np.asarray(s["miscoverage_per_rep"], dtype=float)
              for s in payload["scenarios"]]
    n = len(arrays[0])
    rng = np.random.default_rng(12345)
    maxima = np.empty(2000)
    for b in range(2000):
        idx = rng.integers(0, n, n)
        maxima[b] = max(a[idx].mean() for a in arrays)
    recomputed = float(np.percentile(maxima, 95))
    # Percentile bootstrap noise at 2,000 draws, not a tolerance on the value.
    assert abs(recomputed - payload["simultaneous_upper_95"]) < 0.002


def test_gate_flag_matches_the_stored_numbers(payload):
    bound = payload["simultaneous_upper_95"]
    expected = (not payload["pilot"]) and bound <= payload["upper_bound_limit"]
    assert payload["passes_gate"] is bool(expected)


def test_pilot_flag_matches_the_repetition_count(payload):
    reps = {s["reps"] for s in payload["scenarios"]}
    assert len(reps) == 1
    assert payload["pilot"] is (reps.pop() < payload["acceptance_reps"])
