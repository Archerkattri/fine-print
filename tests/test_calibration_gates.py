"""P1 calibration gates (V4 test delta): v1 import asserts incl. WSC/ERT,
diabetes coverage ±3pp, hash-record presence."""

import mapie
from mapie.classification import SplitConformalClassifier  # noqa: F401
from mapie.metrics.calibration import expected_calibration_error  # noqa: F401
from mapie.regression import SplitConformalRegressor  # noqa: F401
from mapie.risk_control import BinaryClassificationController  # noqa: F401

from fineprint.diabetes_conformal import run_diabetes_split_conformal


def test_mapie_pin_and_v1_imports():
    assert mapie.__version__ == "1.5.0", mapie.__version__
    from mapie.risk_control.methods import ltt_procedure  # noqa: F401


def test_wsc_ert_symbols_present():
    from mapie.metrics.conditional import (  # noqa: F401
        excess_risk_target_coverage,
        worst_slab_coverage,
    )


def test_fwer_helpers_present():
    import mapie.risk_control.methods as m

    names = [n for n in dir(m)
             if any(k in n.lower() for k in ("bonferr", "holm", "sequence", "fwer"))]
    assert names, "no FWER helpers in mapie.risk_control.methods"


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
