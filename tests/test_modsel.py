"""Implementation tests for the selection-aware conformal comparators.

These pin the residual-score construction from Liang, Zhu & Barber (2026)
against hand-computed values and the structural properties the method relies
on. They do not re-prove the coverage theorem; that is the paper's job.
"""
from __future__ import annotations

import numpy as np
import pytest

from fineprint.modsel import (
    conformal_rank,
    modsel_candidates,
    modsel_covered,
    rank_pair,
    union_length,
    yk_baseline,
)


def test_conformal_rank_matches_the_split_conformal_index():
    # n=9, alpha=0.1 -> k = ceil(10 * 0.9) = 9 (the largest residual).
    assert conformal_rank(9, 0.1) == 9
    # n=99, alpha=0.1 -> k = ceil(100 * 0.9) = 90.
    assert conformal_rank(99, 0.1) == 90
    assert conformal_rank(100, 0.1) == 91


def test_rank_pair_returns_the_two_order_statistics():
    r = np.arange(1.0, 10.0)  # 1..9, already sorted
    lo, hi = rank_pair(r, 9)
    assert (lo, hi) == (8.0, 9.0)
    lo, hi = rank_pair(r, 5)
    assert (lo, hi) == (4.0, 5.0)


def test_rank_pair_rejects_unsorted_or_out_of_range():
    with pytest.raises(ValueError):
        rank_pair(np.array([2.0, 1.0]), 2)
    with pytest.raises(ValueError):
        rank_pair(np.array([1.0, 2.0]), 1)
    with pytest.raises(ValueError):
        rank_pair(np.array([1.0, 2.0]), 3)


def test_yk_baseline_picks_smallest_threshold_and_breaks_ties_by_name():
    winner, u = yk_baseline({"b": 3.0, "a": 1.0, "c": 2.0})
    assert (winner, u) == ("a", 1.0)
    winner, u = yk_baseline({"b": 1.0, "a": 1.0})
    assert winner == "a"


def test_modsel_set_always_contains_the_yk_winner():
    s_hi = {"a": 3.0, "b": 1.0, "c": 2.0}
    s_lo = {"a": 2.5, "b": 0.5, "c": 1.9}
    filtered, u = modsel_candidates(s_lo, s_hi)
    winner, _ = yk_baseline(s_hi)
    assert winner in filtered
    assert u == 1.0


def test_modsel_set_excludes_models_that_cannot_win():
    # u = 2; only models with S_(k-1) <= 2 can win for some label.
    filtered, u = modsel_candidates({"a": 1.0, "b": 2.0, "c": 3.0},
                                    {"a": 2.0, "b": 2.0, "c": 2.0})
    assert u == 2.0
    assert filtered == ["a", "b"]


def test_hand_computed_single_candidate_set():
    # k=9 example: model B has the smallest S_(k) and is the only one that
    # can win, so the ModSel set is exactly B's interval.
    s_lo = {"A": 8.0, "B": 1.0, "C": 5.0}
    s_hi = {"A": 10.0, "B": 2.0, "C": 5.0}
    filtered, u = modsel_candidates(s_lo, s_hi)
    assert (filtered, u) == (["B"], 2.0)
    centers = [7.0]  # f_B at the test point
    assert union_length(centers, u) == 4.0
    assert modsel_covered(9.0, centers, u) is True
    assert modsel_covered(9.1, centers, u) is False


def test_hand_computed_two_candidate_union():
    centers = [0.0, 3.0]
    u = 2.0
    # [-2, 2] and [1, 5] overlap; union is [-2, 5], length 7.
    assert union_length(centers, u) == pytest.approx(7.0)
    assert modsel_covered(4.0, centers, u) is True
    assert modsel_covered(6.0, centers, u) is False


def test_union_length_disjoint_intervals():
    # [-1, 1] and [4, 6] do not overlap; total length 4.
    assert union_length([0.0, 5.0], 1.0) == pytest.approx(4.0)


def test_modsel_set_contains_the_yk_interval_pointwise():
    rng = np.random.default_rng(0)
    for _ in range(200):
        centers = rng.normal(size=3)
        u = float(rng.uniform(0.1, 2.0))
        winner = int(rng.integers(0, 3))
        for y in rng.normal(size=10):
            yk = abs(y - centers[winner]) <= u
            if yk:
                assert modsel_covered(y, centers, u)
