"""LTT selection runs + FWER controlled on synthetic truth."""

from fineprint.ltt_diabetes import ALPHA, diabetes_fpr_ltt, synthetic_fwer


def test_ltt_selects_valid_thresholds():
    out = diabetes_fpr_ltt()
    assert out["n_cal"] > 0 and out["n_test"] > 0
    assert out["selected_idx"], out  # empty selection = vacuous, fail loudly
    # Held-out FPR at selected thresholds stays near target (slack for n~110).
    worst = max(out["test_fprs"].values())
    assert worst <= ALPHA + 0.08, out


def test_fwer_controlled_on_synthetic():
    out = synthetic_fwer()
    # Nominal 0.05; bound loose for 200 reps (se ~1.5pp) + Holm conservatism.
    assert out["empirical_fwer"] <= 0.10, out
