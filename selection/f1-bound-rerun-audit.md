# F1 simultaneous-bound audit

Status: **re-analysis of the committed artifact**, not an external review. It re-derives the acceptance number from the stored per-repetition values three ways: the same max-statistic bootstrap with a different seed and twice the draws (a reproducibility check), a Bonferroni t bound, and an analytic independent-normal joint bound (two different combination rules, so the gate decision does not depend on the bootstrap).

- artifact `selection/repetitions-rerun.json`; alpha 0.1, limit 0.12, reps per scenario 2000, seed base 20261105
- stored simultaneous bound: **0.101575**
- recomputed percentile bootstrap (different seed, 20,000 draws): **0.101600**
- recomputed Bonferroni t bounds (max over scenarios): **0.102247**
- recomputed analytic independent-normal joint bound: **0.101595**
- gate limit 0.12: all three methods agree it passes; margins 0.018400 (bootstrap), 0.017753 (Bonferroni), 0.018405 (analytic)

## Per-scenario recomputation

| scenario | reps | mean | SE | stored mean | stored cluster | t+Bonferroni | z (mean - alpha)/SE | share of reps above alpha |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| linear_n500 | 2000 | 0.099120 | 0.000945 | 0.099120 | 0.100685 | 0.101239 | -0.93 | 0.407 |
| hetero_n500 | 2000 | 0.098405 | 0.000929 | 0.098405 | 0.099930 | 0.100487 | -1.72 | 0.395 |
| nonlinear_n200 | 2000 | 0.098975 | 0.001460 | 0.098975 | 0.101388 | 0.102247 | -0.70 | 0.359 |
| heavytail_n1000 | 2000 | 0.099957 | 0.000698 | 0.099957 | 0.101098 | 0.101522 | -0.06 | 0.447 |

The stored per-scenario means reproduce exactly from the stored per-repetition values (max discrepancy 2.8e-17), and the per-scenario cluster bounds agree with the stored column to bootstrap noise.

Per-scenario miscoverage is `1 - covered / n_test`, so it lives on a grid of step `1 / n_test` (distinct values: linear_n500 27, hetero_n500 26, nonlinear_n200 18, heavytail_n1000 41), and storing six decimals loses no information: the recomputation is exact, not approximate.

## What the bound does and does not say

The three rules differ in how much dependence they assume, and that is why their margins differ. Each repetition index uses the same seed in every scenario (`seed_base + rep`), so the four scenario means are paired rather than independent; the max-statistic bootstrap resamples repetition indices jointly and therefore uses that pairing, while Bonferroni and the independent-normal joint bound ignore it and must pay for it with a wider interval. The preregistered acceptance statistic is the max-statistic bootstrap; the other two are conservative cross-checks whose margins are reported above.

- It bounds the **mean miscoverage of the procedure** across independent repetitions: with ~95% confidence the largest scenario's mean miscoverage is at most 0.1016. It is a statement about the procedure's average behaviour, not about the next dataset.
- It is not a per-dataset guarantee, not a conditional-coverage claim, and not a statement about distribution shift: each repetition draws from the same scenario distribution, so exchangeability holds by construction.
- The point estimates sit at or just below alpha (largest scenario mean 0.099957 for `heavytail_n1000`), so the procedure is calibrated rather than conservative. That is the expected outcome for split conformal on IID data and it is why the margin to the 0.12 limit is large: the limit is 0.02 above alpha while the sampling error at 2,000 repetitions is about 0.0015.
- Calibration test against alpha (not part of the gate): every scenario is within 1.96 SE of alpha. A two-sided test is the wrong acceptance rule here (F1 asks for an upper bound, not equality), so this is reported as a diagnostic.

## Independence checks in the protocol

- Repetitions use consecutive seed integers into `default_rng`, which gives independent PCG64 streams; repetitions are the independent unit.
- Within a repetition, dev/select/calibration/final are disjoint index sets from one permutation, so calibration and final rows are exchangeable and the final rows are untouched by fitting, selection and calibration.
- Selection scores candidates on dev+select only; calibration and final labels are never read during selection.

## Determinism and the recorded environment

`selection/repetitions-rerun.json` is a second run of the same command with the
same declared seed base (20261105) and 2,000 repetitions. Its payload is
**identical** to `selection/repetitions.json`: all four per-repetition
miscoverage vectors match element for element and every per-scenario mean
matches exactly. The two files differ only in JSON formatting, not in content.
That establishes determinism of the pipeline at a fixed seed; it is not an
independent replication, because the seeds are the same.

The manifests record the environment of both runs as joblib 1.5.3, pandas
3.0.5, scikit-learn 1.9.0, numpy 2.5.3, scipy 1.18.1, MAPIE 1.5.0, Python
3.12.10 on Windows 11 AMD64. `requirements.lock` and `pyproject.toml` pin
joblib 1.6.0, pandas 2.3.3 and scikit-learn 1.9.1. The recorded runs therefore
came from a slightly older stack than the lock, and the lock should not be
described as the environment that produced them.

What this does not affect: the acceptance number is re-derived above from the
stored per-repetition values alone, so the audit of the bound is independent of
which of those two stacks ran it. What it does affect: a claim that the locked
stack reproduces the exact numbers is untested. Re-running the acceptance study
on the locked stack would test it, but that is a new run on a declared dataset
and would need its own preregistration rather than replacing the committed
result.
