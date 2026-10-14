"""P1 empirical coverage and data-hash gates."""

from fineprint.diabetes_conformal import run_diabetes_split_conformal


def test_diabetes_coverage_gate():
    # n_test=89 -> binomial se ~3.2pp, so a single split cannot resolve a
    # ±3pp gate. Average over 10 seeds (se ~1pp); per-seed sizes asserted.
    covs = []
    for s in range(10):
        out = run_diabetes_split_conformal(seed_tr=s, seed_cf=100 + s)
        assert out["n_test"] > 0 and out["n_cal"] > 0
        covs.append(out["coverage"])
    mean_cov = sum(covs) / len(covs)
    assert 0.87 <= mean_cov <= 0.93, (mean_cov, [round(c, 3) for c in covs])


def test_hash_records_present():
    from pathlib import Path

    sel = Path(__file__).resolve().parent.parent / "selection"
    assert (sel / "SHA256SUMS").exists(), "run scripts/record_diabetes_hashes.py"
    assert (sel / "HASHES.md").exists()
