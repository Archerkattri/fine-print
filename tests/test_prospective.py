"""Prospective protocol mechanics: disjoint splits, deterministic winner,
locked-final evaluated once, ECE baseline finite. No thresholds asserted."""

from fineprint.prospective import (
    CANDIDATES,
    ece_baseline,
    prospective_splits,
    run_prospective,
)


def test_splits_disjoint_and_stable():
    a, b = prospective_splits(), prospective_splits()
    assert a["sha256"] == b["sha256"]
    sets = [set(a[k]) for k in ("dev", "select", "final")]
    assert all(len(x & y) == 0 for i, x in enumerate(sets) for y in sets[i + 1:])
    assert sum(len(s) for s in sets) == 442


def test_prospective_deterministic_valid():
    a, b = run_prospective(), run_prospective()
    assert a == b
    assert a["winner"] in CANDIDATES
    assert a["final"]["n_test"] == a["n"]["final"] > 0
    assert 0.0 <= a["final"]["coverage"] <= 1.0
    assert a["final"]["mean_width"] > 0


def test_ece_baseline_finite():
    from sklearn.datasets import load_diabetes

    X, y = load_diabetes(return_X_y=True)
    out = ece_baseline(X, y, prospective_splits()["dev"])
    assert 0.0 <= out["ece"] <= 1.0 and out["n_test"] > 0
