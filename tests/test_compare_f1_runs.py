"""Tests for the F1 run comparator.

The comparator backs the robustness claims, so its verdict must not depend on
dict ordering and must actually see a per-repetition change, not just a changed
summary.
"""
from __future__ import annotations

import copy
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import compare_f1_runs as cmp  # noqa: E402


def _payload():
    scenarios = []
    for i, name in enumerate(("linear_n500", "hetero_n500")):
        scenarios.append({
            "scenario": name,
            "reps": 3,
            "n": 100,
            "p": 0.1,
            "mean_miscoverage": 0.1,
            "median_miscoverage": 0.1,
            "mean_width": 1.0,
            "cluster_upper_95": 0.11,
            "binomial_upper_95": 0.12,
            "passes_gate": True,
            "kind": "synthetic",
            "miscoverage_per_rep": [0.09 + 0.001 * i, 0.10, 0.11],
        })
    return {
        "acceptance_reps": 3,
        "alpha": 0.1,
        "bound_rule": "test",
        "seed_base": 1,
        "simultaneous_upper_95": 0.1016,
        "upper_bound_limit": 0.12,
        "passes_gate": True,
        "scenarios": scenarios,
    }


def test_identical_payloads_compare_equal():
    a = _payload()
    b = copy.deepcopy(a)
    out = cmp.compare(a, b)
    assert out["identical"] is True
    assert out["n_differences"] == 0
    assert all(row["n_differing"] == 0 for row in out["per_scenario"].values())


def test_one_per_repetition_value_is_a_difference():
    a = _payload()
    b = copy.deepcopy(a)
    b["scenarios"][0]["miscoverage_per_rep"][1] = 0.100001
    out = cmp.compare(a, b)
    assert out["identical"] is False
    diff = out["differences"][0]
    assert diff["field"] == "miscoverage_per_rep"
    assert diff["n_differing"] == 1
    assert diff["first_index"] == 1
    assert out["per_scenario"]["linear_n500"]["max_abs_difference"] == pytest.approx(
        1e-6, rel=0, abs=1e-12)


def test_changed_bound_is_a_difference():
    a = _payload()
    b = copy.deepcopy(a)
    b["simultaneous_upper_95"] = 0.1017
    out = cmp.compare(a, b)
    assert out["identical"] is False
    assert any(d["field"] == "simultaneous_upper_95"
               for d in out["differences"])


def test_scenario_order_does_not_matter():
    a = _payload()
    b = copy.deepcopy(a)
    b["scenarios"].reverse()
    assert cmp.compare(a, b)["identical"] is True
