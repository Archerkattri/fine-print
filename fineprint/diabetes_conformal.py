"""Split-conformal regression on sklearn diabetes (exec-support C4 pattern 1).

v1 API only: fit -> conformalize -> predict_interval. Gate: coverage 0.90 ±3pp.
"""
from __future__ import annotations

import numpy as np
from mapie.regression import SplitConformalRegressor
from sklearn.datasets import load_diabetes
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import train_test_split

RANDOM_STATE_TR = 0
RANDOM_STATE_CF = 1
CONFIDENCE_LEVEL = 0.9


def conformal_fit_eval(X, y, estimator, seed_tr: int, seed_cf: int,
                       X_te=None, y_te=None, return_rows: bool = False,
                       X_cf=None, y_cf=None) -> dict:
    """Fit + conformalize on (X, y) splits; eval on given test or holdout.

    If X_cf/y_cf are provided, fit on (X, y), conformalize on that separate
    calibration set, and evaluate on X_te/y_te. Otherwise, preserve the
    internal train/calibration/test split behavior.
    Returns coverage/width/counts. Estimator must be a fresh regressor.
    With return_rows, also includes per-row lists (lo/hi/y) for CIs.
    """
    if (X_te is None) != (y_te is None):
        raise ValueError("X_te and y_te must be provided together")
    if (X_cf is None) != (y_cf is None):
        raise ValueError("X_cf and y_cf must be provided together")
    if X_cf is not None:
        if X_te is None or y_te is None:
            raise ValueError("separate calibration data requires explicit test data")
        X_tr, y_tr = X, y
    else:
        X_tr, X_rest, y_tr, y_rest = train_test_split(
            X, y, test_size=0.4, random_state=seed_tr)
        if X_te is None:
            X_cf, X_te, y_cf, y_te = train_test_split(
                X_rest, y_rest, test_size=0.5, random_state=seed_cf)
        else:
            X_cf, y_cf = X_rest, y_rest
    mapie = SplitConformalRegressor(
        estimator=estimator,
        confidence_level=CONFIDENCE_LEVEL,
        prefit=False,
    )
    mapie.fit(X_tr, y_tr)
    mapie.conformalize(X_cf, y_cf)
    _, y_pis = mapie.predict_interval(X_te)
    assert y_pis.ndim == 3 and y_pis.shape[1] == 2, y_pis.shape
    lo, hi = y_pis[:, 0, 0], y_pis[:, 1, 0]
    cov = float(np.mean((y_te >= lo) & (y_te <= hi)))
    width = float(np.mean(hi - lo))
    out = {"coverage": cov, "mean_width": width, "n_test": int(len(y_te)),
           "n_cal": int(len(y_cf)), "n_train": int(len(y_tr))}
    if return_rows:
        out["rows"] = {"lo": [float(v) for v in lo],
                       "hi": [float(v) for v in hi],
                       "y": [float(v) for v in np.asarray(y_te).reshape(-1)]}
    return out


def run_diabetes_split_conformal(
    seed_tr: int = RANDOM_STATE_TR, seed_cf: int = RANDOM_STATE_CF,
) -> dict:
    X, y = load_diabetes(return_X_y=True)
    return conformal_fit_eval(X, y, LinearRegression(), seed_tr, seed_cf)
