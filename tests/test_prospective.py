"""Data-backed prospective selection pipeline and split-rank stability."""

from fineprint.prospective import (
    CANDIDATES,
    run_prospective,
)


def test_prospective_deterministic_valid():
    a, b = run_prospective(), run_prospective()
    assert a == b
    assert a["winner"] in CANDIDATES
    assert a["final"]["n_test"] == a["n"]["final"] > 0
    assert a["final"]["n_cal"] == a["n"]["calibration"]
    assert a["final"]["n_train"] == a["n"]["dev"] + a["n"]["select"]
    assert 0.0 <= a["final"]["coverage"] <= 1.0
    assert a["final"]["mean_width"] > 0


def test_winners_by_seed_mechanics():
    from fineprint.prospective import CANDIDATES, winners_by_seed
    a = winners_by_seed("diabetes", seeds=(7, 11))
    b = winners_by_seed("diabetes", seeds=(7, 11))
    assert a == b
    assert set(a["win_counts"]) <= set(CANDIDATES)
    assert sum(a["win_counts"].values()) == 2
    assert all(v["winner"] in v["select_rank"] for k, v in a.items()
               if k != "win_counts")
