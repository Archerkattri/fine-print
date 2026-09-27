"""Prospective protocol mechanics: disjoint splits, deterministic winner,
locked-final evaluated once, ECE baseline finite. No thresholds asserted."""

from fineprint.prospective import (
    CANDIDATES,
    bootstrap_cis,
    ece_baseline,
    locked_final_eval,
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


def test_bootstrap_cis_contain_point_and_deterministic():
    from fineprint.prospective import load_dataset
    X, y = load_dataset("diabetes")
    splits = prospective_splits(7, len(X))
    out = locked_final_eval(X, y, splits, "linear", 7, return_rows=True)
    assert len(out["rows"]["y"]) == out["n_test"] > 0
    a, b = bootstrap_cis(out["rows"]), bootstrap_cis(out["rows"])
    assert a == b
    assert a["coverage"][1] <= a["coverage"][0] <= a["coverage"][2]
    assert a["mean_width"][1] <= a["mean_width"][0] <= a["mean_width"][2]
    assert 0.0 <= a["coverage"][1] and a["coverage"][2] <= 1.0


def test_winners_by_seed_mechanics():
    from fineprint.prospective import CANDIDATES, winners_by_seed
    a = winners_by_seed("diabetes", seeds=(7, 11))
    b = winners_by_seed("diabetes", seeds=(7, 11))
    assert a == b
    assert set(a["win_counts"]) <= set(CANDIDATES)
    assert sum(a["win_counts"].values()) == 2
    assert all(v["winner"] in v["select_rank"] for k, v in a.items()
               if k != "win_counts")
