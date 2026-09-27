"""Prospective held-out protocol for calibration selection (P1 live gate).

DEV/SELECT/FINAL row splits on diabetes (fixed seed, hashed indices).
Candidates = real base-estimator variants under split-conformal; ranks on
dev and select by (coverage-ok, then min width); winner picked on SELECT;
winner refit on DEV+SELECT and evaluated ONCE on locked FINAL.

Plus an ECE baseline (probcal shape) on the binarized target for context.
Tests assert mechanics/disjointness/determinism, never thresholds.
"""
from __future__ import annotations

import hashlib

import numpy as np
from mapie.metrics.calibration import expected_calibration_error
from sklearn.datasets import load_diabetes
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression, LogisticRegression, Ridge
from sklearn.model_selection import train_test_split

from fineprint.diabetes_conformal import CONFIDENCE_LEVEL, conformal_fit_eval

SPLIT_SEED = 7
COVERAGE_FLOOR = 0.87  # select among candidates clearing this on select


def load_dataset(name: str):
    if name == "diabetes":
        return load_diabetes(return_X_y=True)
    if name == "house_16H":
        from fineprint.openml_house import load_house

        X, y, _ = load_house()
        return X, y
    raise KeyError(name)


def make_estimator(name: str):
    if name == "linear":
        return LinearRegression()
    if name == "ridge":
        return Ridge(alpha=1.0)
    if name == "rf":
        return RandomForestRegressor(n_estimators=50, random_state=0, n_jobs=1)
    raise KeyError(name)


CANDIDATES = ("linear", "ridge", "rf")


def prospective_splits(seed: int = SPLIT_SEED, n: int = 442) -> dict[str, np.ndarray]:
    """Disjoint dev/select/final row indices (50/25/25) + sha record."""
    idx = np.arange(n)
    dev, rest = train_test_split(idx, test_size=0.5, random_state=seed)
    sel, final = train_test_split(rest, test_size=0.5, random_state=seed + 1)
    out = {"dev": np.sort(dev), "select": np.sort(sel), "final": np.sort(final)}
    blob = repr({k: v.tolist() for k, v in out.items()}).encode()
    out["sha256"] = hashlib.sha256(blob).hexdigest()
    return out


def _score_table(X, y, idx, seed_base: int,
               return_rows: bool = False) -> dict[str, dict]:
    return {
        name: conformal_fit_eval(
            X[idx], y[idx], make_estimator(name),
            seed_tr=seed_base, seed_cf=seed_base + 1,
            return_rows=return_rows)
        for name in CANDIDATES
    }


def locked_final_eval(X, y, splits, winner: str, seed: int,
                      return_rows: bool = False) -> dict:
    """Refit winner on DEV+SELECT pool, evaluate once on FINAL rows."""
    pool = np.sort(np.concatenate([splits["dev"], splits["select"]]))
    return conformal_fit_eval(
        X[pool], y[pool], make_estimator(winner),
        seed_tr=seed + 20, seed_cf=seed + 21,
        X_te=X[splits["final"]], y_te=y[splits["final"]],
        return_rows=return_rows)


def bootstrap_cis(rows: dict, n_boot: int = 2000, seed: int = 0) -> dict:
    """Percentile bootstrap CIs (95%) for coverage + mean width."""
    lo = np.asarray(rows["lo"], dtype=float)
    hi = np.asarray(rows["hi"], dtype=float)
    y = np.asarray(rows["y"], dtype=float)
    covered = ((y >= lo) & (y <= hi)).astype(float)
    widths = hi - lo
    rng = np.random.default_rng(seed)
    n = len(y)
    covs, mws = np.empty(n_boot), np.empty(n_boot)
    for b in range(n_boot):
        i = rng.integers(0, n, n)
        covs[b] = covered[i].mean()
        mws[b] = widths[i].mean()
    return {
        "coverage": (float(covered.mean()),
                     float(np.percentile(covs, 2.5)),
                     float(np.percentile(covs, 97.5))),
        "mean_width": (float(widths.mean()),
                       float(np.percentile(mws, 2.5)),
                       float(np.percentile(mws, 97.5))),
        "n_boot": n_boot,
    }


def rank_candidates(table: dict[str, dict]) -> list[str]:
    """Coverage-floor rank, then min width (deterministic tie-break)."""
    def key(name):
        m = table[name]
        ok = 0 if m["coverage"] >= COVERAGE_FLOOR else 1
        return (ok, m["mean_width"], name)
    return sorted(table, key=key)


def winners_by_seed(dataset: str, seeds=(7, 11, 23, 42, 99)) -> dict:
    """Select-split winner per split-seed: quantifies rank stability.

    Each seed repartitions dev/select/final; the select table is
    rescored and ranked. Stable selection => one winner everywhere.
    """
    X, y = load_dataset(dataset)
    out = {}
    for seed in seeds:
        splits = prospective_splits(seed, len(X))
        rank = rank_candidates(_score_table(X, y, splits["select"], seed + 10))
        out[seed] = {"select_rank": rank, "winner": rank[0]}
    wins: dict[str, int] = {}
    for v in out.values():
        wins[v["winner"]] = wins.get(v["winner"], 0) + 1
    out["win_counts"] = wins
    return out


def ece_baseline(X, y, idx, seed: int = SPLIT_SEED) -> dict:
    """ECE of logistic regression on median-binarized target (dev idx)."""
    yb = (y > np.median(y)).astype(int)
    X_tr, X_te, y_tr, y_te = train_test_split(
        X[idx], yb[idx], test_size=0.3, random_state=seed)
    clf = LogisticRegression(max_iter=5000).fit(X_tr, y_tr)
    proba = clf.predict_proba(X_te)
    ece = float(expected_calibration_error(y_te, proba))
    return {"ece": ece, "n_test": int(len(y_te))}


def run_prospective(seed: int = SPLIT_SEED, dataset: str = "diabetes") -> dict:
    X, y = load_dataset(dataset)
    splits = prospective_splits(seed, len(X))
    dev_idx, sel_idx, fin_idx = splits["dev"], splits["select"], splits["final"]
    sets = [set(dev_idx), set(sel_idx), set(fin_idx)]
    assert all(len(a & b) == 0 for i, a in enumerate(sets) for b in sets[i + 1:])
    dev_table = _score_table(X, y, dev_idx, seed)
    sel_table = _score_table(X, y, sel_idx, seed + 10)
    dev_rank = rank_candidates(dev_table)
    sel_rank = rank_candidates(sel_table)
    winner = sel_rank[0]
    # Locked final: refit winner on DEV+SELECT pool, evaluate once on FINAL.
    final_out = locked_final_eval(X, y, splits, winner, seed)
    return {
        "seed": seed,
        "dataset": dataset,
        "split_sha256": splits["sha256"],
        "n": {k: int(len(splits[k])) for k in ("dev", "select", "final")},
        "confidence_level": CONFIDENCE_LEVEL,
        "coverage_floor": COVERAGE_FLOOR,
        "dev_table": dev_table,
        "select_table": sel_table,
        "dev_rank": dev_rank,
        "select_rank": sel_rank,
        "winner": winner,
        "winner_stable": bool(dev_rank[0] == winner),
        "final": final_out,
        "ece_baseline": ece_baseline(X, y, dev_idx, seed),
    }
