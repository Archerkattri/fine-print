"""F1 repetition study: independent IID draws through the full protocol.

Each repetition draws a fresh dataset, splits it into dev/select/calibration/
final, selects a candidate on select, freezes it, calibrates on untouched
calibration labels, and evaluates once on final rows. Repetitions are the
independent units; test rows inside one repetition are not.

Primary diagnostic: marginal miscoverage per repetition. Acceptance (plan F1)
is a simultaneous one-sided 95% upper bound no greater than 0.12 at
alpha = 0.10. A run below `ACCEPTANCE_REPS` is a pilot, never a pass.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.stats import beta

from fineprint.diabetes_conformal import CONFIDENCE_LEVEL, conformal_fit_eval
from fineprint.prospective import CANDIDATES, make_estimator, rank_candidates

ALPHA = 0.10  # nominal miscoverage; CONFIDENCE_LEVEL is 0.90
ACCEPTANCE_REPS = 2000
UPPER_BOUND_LIMIT = 0.12


@dataclass(frozen=True)
class Scenario:
    name: str
    n: int
    p: int
    kind: str

    def draw(self, seed: int) -> tuple[np.ndarray, np.ndarray]:
        rng = np.random.default_rng(seed)
        X = rng.standard_normal((self.n, self.p))
        coef = np.linspace(1.0, 0.25, self.p)
        signal = X @ coef
        if self.kind == "linear":
            noise = rng.standard_normal(self.n)
        elif self.kind == "hetero":
            noise = rng.standard_normal(self.n) * (1.0 + np.abs(X[:, 0]))
        elif self.kind == "nonlinear":
            signal = X[:, 0] ** 2 + 0.5 * signal
            noise = rng.standard_normal(self.n)
        elif self.kind == "heavytail":
            signal = signal / np.sqrt(self.p) * 2.0
            noise = rng.standard_t(df=3, size=self.n) / np.sqrt(3.0)
        else:  # pragma: no cover - guarded by SCENARIOS
            raise KeyError(self.kind)
        return X, signal + noise


# Preregistered before the run: changing this table changes the manifest hash.
SCENARIOS = {
    "linear_n500": Scenario("linear_n500", n=500, p=10, kind="linear"),
    "hetero_n500": Scenario("hetero_n500", n=500, p=10, kind="hetero"),
    "nonlinear_n200": Scenario("nonlinear_n200", n=200, p=6, kind="nonlinear"),
    "heavytail_n1000": Scenario("heavytail_n1000", n=1000, p=12, kind="heavytail"),
}


def role_indices(n: int, seed: int) -> dict[str, np.ndarray]:
    """40/20/20/20 split, disjoint by construction."""
    idx = np.random.default_rng(seed).permutation(n)
    n_dev = int(round(0.4 * n))
    n_sel = int(round(0.2 * n))
    n_cal = int(round(0.2 * n))
    dev = idx[:n_dev]
    select = idx[n_dev:n_dev + n_sel]
    calibration = idx[n_dev + n_sel:n_dev + n_sel + n_cal]
    final = idx[n_dev + n_sel + n_cal:]
    return {
        "dev": dev,
        "select": select,
        "calibration": calibration,
        "final": final,
    }


def one_repetition(
    scenario: Scenario, rep: int, seed_base: int = 20261105
) -> dict:
    seed = seed_base + rep
    X, y = scenario.draw(seed)
    roles = role_indices(len(X), seed + 1)
    # Selection may use dev+select (never calibration/final). Scoring the
    # select rows alone would leave too few internal calibration rows at
    # small n, which MAPIE rejects.
    pool = np.sort(np.concatenate([roles["dev"], roles["select"]]))
    select_table = {
        name: conformal_fit_eval(
            X[pool], y[pool], make_estimator(name),
            seed_tr=seed + 2, seed_cf=seed + 3,
        )
        for name in CANDIDATES
    }
    winner = rank_candidates(select_table)[0]
    final = conformal_fit_eval(
        X[pool], y[pool], make_estimator(winner),
        seed_tr=seed + 4, seed_cf=seed + 5,
        X_te=X[roles["final"]], y_te=y[roles["final"]],
        X_cf=X[roles["calibration"]], y_cf=y[roles["calibration"]],
        return_rows=True,
    )
    return {
        "rep": rep,
        "seed": seed,
        "winner": winner,
        "miscoverage": 1.0 - final["coverage"],
        "mean_width": final["mean_width"],
        "n_final": final["n_test"],
        "rows_covered": int(round(final["coverage"] * final["n_test"])),
    }


def cluster_upper_bound(
    values, confidence: float = 0.95, n_boot: int = 10_000, seed: int = 0
) -> float:
    """One-sided percentile bootstrap over independent repetitions."""
    values = np.asarray(values, dtype=float)
    rng = np.random.default_rng(seed)
    n = len(values)
    means = np.empty(n_boot)
    for b in range(n_boot):
        means[b] = values[rng.integers(0, n, n)].mean()
    return float(np.percentile(means, 100 * confidence))


def binomial_upper_bound(successes: int, trials: int, confidence: float = 0.95) -> float:
    """Exact one-sided Clopper-Pearson bound (conservative reference)."""
    if trials <= 0:
        return float("nan")
    if successes >= trials:
        return 1.0
    return float(beta.ppf(confidence, successes + 1, trials - successes))


def simultaneous_upper_bound(
    arrays, confidence: float = 0.95, n_boot: int = 10_000, seed: int = 0
) -> float:
    """One-sided upper bound that holds for every scenario at once.

    Max-statistic percentile bootstrap: resample repetition indices, take
    the largest scenario mean in each draw, and use its `confidence`
    quantile. This bounds the joint event {all scenario means <= bound},
    which is what the F1 wording asks for; per-scenario 95% bounds do not
    provide that guarantee.
    """
    arrays = [np.asarray(a, dtype=float) for a in arrays]
    if not arrays:
        return float("nan")
    n = len(arrays[0])
    if any(len(a) != n for a in arrays):
        raise ValueError("scenario arrays must have equal length")
    rng = np.random.default_rng(seed)
    maxima = np.empty(n_boot)
    for b in range(n_boot):
        idx = rng.integers(0, n, n)
        maxima[b] = max(a[idx].mean() for a in arrays)
    return float(np.percentile(maxima, 100 * confidence))


def run_scenario(
    scenario: Scenario, reps: int, seed_base: int = 20261105
) -> dict:
    results = [one_repetition(scenario, rep, seed_base) for rep in range(reps)]
    mis = [r["miscoverage"] for r in results]
    # Conservative binary view: did this repetition's procedure cover the
    # majority of its final rows? Reported alongside the cluster bound.
    covered_majority = sum(1 for r in results if r["miscoverage"] <= ALPHA)
    return {
        "scenario": scenario.name,
        "n": scenario.n,
        "p": scenario.p,
        "kind": scenario.kind,
        "reps": reps,
        "mean_miscoverage": float(np.mean(mis)),
        "median_miscoverage": float(np.median(mis)),
        "mean_width": float(np.mean([r["mean_width"] for r in results])),
        "cluster_upper_95": cluster_upper_bound(mis, seed=seed_base),
        "binomial_upper_95": binomial_upper_bound(covered_majority, reps),
        "miscoverage_per_rep": [float(v) for v in mis],
        "winners": {name: sum(1 for r in results if r["winner"] == name)
                    for name in CANDIDATES},
        "per_rep": results,
    }
