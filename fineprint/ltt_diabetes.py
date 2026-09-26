"""LTT risk control + FWER reproduction (V4 gates).

MAPIE as APPLICATION (zero method novelty). LTT via `ltt_procedure` on
binarized-diabetes FPR across thresholds; FWER via `control_fwer` on a
seeded synthetic family with true nulls by construction.
"""
from __future__ import annotations

import numpy as np
from mapie.risk_control.methods import control_fwer, ltt_procedure
from sklearn.datasets import load_diabetes
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split

ALPHA = 0.10   # target FPR level
DELTA = 0.10   # LTT/FWER confidence
THRESHOLDS = np.arange(0.1, 0.91, 0.05)


def diabetes_fpr_ltt(seed: int = 0) -> dict:
    X, y = load_diabetes(return_X_y=True)
    yb = (y > np.median(y)).astype(int)  # binarized decision target (recorded rule)
    X_tr, X_rest, y_tr, y_rest = train_test_split(X, yb, test_size=0.5, random_state=seed)
    X_cf, X_te, y_cf, y_te = train_test_split(X_rest, y_rest, test_size=0.5,
                                              random_state=seed + 1)
    clf = LogisticRegression(max_iter=5000).fit(X_tr, y_tr)
    s_cf = clf.predict_proba(X_cf)[:, 1]
    s_te = clf.predict_proba(X_te)[:, 1]

    def fpr_at(scores: np.ndarray, labels: np.ndarray, t: float) -> float:
        pred = (scores >= t).astype(int)
        fp = int(((pred == 1) & (labels == 0)).sum())
        neg = int((labels == 0).sum())
        return fp / max(neg, 1)

    r_hat = np.array([[fpr_at(s_cf, y_cf, t) for t in THRESHOLDS]])  # (1, k)
    valid_index, _ = ltt_procedure(
        r_hat=r_hat,
        alpha_np=np.array([[ALPHA]]),          # (1, 1): binary single risk
        delta=DELTA,
        n_obs=np.full_like(r_hat, len(y_cf), dtype=float),
        binary=True,
    )
    sel_idx = [int(i) for i in valid_index[0]]  # per-alpha valid indices
    test_fprs = {i: fpr_at(s_te, y_te, float(THRESHOLDS[i])) for i in sel_idx}
    return {
        "thresholds": [float(t) for t in THRESHOLDS],
        "selected_idx": sel_idx,
        "n_cal": int(len(y_cf)),
        "n_test": int(len(y_te)),
        "test_fprs": test_fprs,
    }


def synthetic_fwer(n_rep: int = 200, m_null: int = 10, m_alt: int = 10,
                   seed: int = 0) -> dict:
    """Empirical FWER: uniform p under true nulls, tiny p under alternatives."""
    nominal = 0.05
    violations = 0
    for r in range(n_rep):
        rs = np.random.default_rng(seed * 1000 + r)
        p_null = rs.random(m_null)          # true nulls: uniform
        p_alt = rs.random(m_alt) * 1e-6     # false nulls: ~0
        sel = control_fwer(np.concatenate([p_null, p_alt]), nominal,
                           "bonferroni_holm")
        if any(int(i) < m_null for i in np.asarray(sel).reshape(-1)):
            violations += 1
    return {"reps": n_rep, "violations": violations,
            "empirical_fwer": violations / n_rep, "nominal": nominal}
