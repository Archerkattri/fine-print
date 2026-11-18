"""Selection-aware conformal comparators for the F1 protocol.

Residual-score constructions from Liang, Zhu & Barber (2026), "Conformal
prediction after data-dependent model selection" (arXiv:2408.07066):

- ``yk_baseline``: select the model with the smallest split-conformal
  quantile on a hold-out set and calibrate on that same hold-out, with no
  correction for the selection (the naive-reuse control).
- ``modsel_cp``: select on the same hold-out, but return the union of the
  intervals of every candidate that could have won for some test label.
  That restores finite-sample marginal validity (Theorem 3.1).

Both are *comparators* for F1, not a change to it. The repository's protocol
selects on the training pool, refits the winner, and calibrates on a disjoint
calibration set; that refit-after-selection step is outside the paper's
"fixed pretrained models" assumption, so the mapping here is a separate
protocol on the same data split, not a drop-in replacement.

Everything in this module is pure: arrays in, numbers out.
"""
from __future__ import annotations

import math

import numpy as np

__all__ = [
    "conformal_rank",
    "rank_pair",
    "yk_baseline",
    "modsel_candidates",
    "union_length",
    "modsel_covered",
]


def conformal_rank(n: int, alpha: float) -> int:
    """One-based rank ``k = ceil((n + 1) * (1 - alpha))``.

    This is the order statistic split conformal uses with ``n`` calibration
    points; the same ``k`` indexes the (k-1)-th and k-th residuals in
    ModSel-CP.
    """
    if n < 1:
        raise ValueError("n must be positive")
    if not 0.0 < alpha < 1.0:
        raise ValueError("alpha must lie in (0, 1)")
    return int(math.ceil((n + 1) * (1.0 - alpha)))


def rank_pair(sorted_residuals, k: int) -> tuple[float, float]:
    """Return ``(S_(k-1), S_(k))`` from sorted residuals, one-based ``k``.

    ``S_(k)`` is the split-conformal threshold for a single model;
    ``S_(k-1)`` is the lower threshold used to decide whether a model could
    win once the test point is folded into the selection.
    """
    r = np.asarray(sorted_residuals, dtype=float)
    if r.ndim != 1 or r.size == 0:
        raise ValueError("residuals must be a non-empty 1-D array")
    if np.any(np.diff(r) < 0):
        raise ValueError("residuals must be sorted")
    if not 2 <= k <= r.size:
        raise ValueError(f"k={k} outside [2, {r.size}]")
    return float(r[k - 2]), float(r[k - 1])


def yk_baseline(s_hi: dict[str, float]) -> tuple[str, float]:
    """Select the model with the smallest ``S_(k)``; return (winner, u).

    ``u`` is the threshold every candidate is calibrated at, and the winner
    is the model whose own interval is narrowest. Ties break by name so the
    result is deterministic.
    """
    if not s_hi:
        raise ValueError("no candidates")
    winner = min(s_hi, key=lambda name: (s_hi[name], name))
    return winner, float(s_hi[winner])


def modsel_candidates(
    s_lo: dict[str, float], s_hi: dict[str, float]
) -> tuple[list[str], float]:
    """Return the competing set and the shared threshold ``u``.

    A model is in the set when its ``S_(k-1)`` does not exceed
    ``u = min S_(k)``, i.e. when some test label could make it the winner.
    The YK winner always qualifies because ``S_(k-1) <= S_(k) = u``.
    """
    if set(s_lo) != set(s_hi):
        raise ValueError("s_lo and s_hi must cover the same models")
    if not s_hi:
        raise ValueError("no candidates")
    _, u = yk_baseline(s_hi)
    names = sorted(s_lo)
    return [name for name in names if s_lo[name] <= u], u


def union_length(centers, u: float) -> float:
    """Length of the union of ``[c - u, c + u]`` over ``centers``."""
    if u < 0:
        raise ValueError("u must be non-negative")
    c = np.sort(np.asarray(centers, dtype=float))
    if c.size == 0:
        return 0.0
    lo, hi = c - u, c + u
    total = 0.0
    cur_lo, cur_hi = float(lo[0]), float(hi[0])
    for a, b in zip(lo[1:], hi[1:]):
        if a <= cur_hi:
            cur_hi = max(cur_hi, float(b))
        else:
            total += cur_hi - cur_lo
            cur_lo, cur_hi = float(a), float(b)
    total += cur_hi - cur_lo
    return float(total)


def modsel_covered(y: float, centers, u: float) -> bool:
    """True when ``y`` lies in the ModSel-CP union at this test point."""
    c = np.asarray(centers, dtype=float)
    if c.size == 0:
        return False
    return bool(np.min(np.abs(c - y)) <= u)
