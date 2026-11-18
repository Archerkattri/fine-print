# F1 comparator: repository protocol vs selection-aware conformal

Status: **new diagnostic experiment, not a gate change.** F1's acceptance statistic is unchanged. This report asks a different question: on the same draws, how do three selection-and-calibration protocols compare in coverage and width?

- alpha: 0.1; repetitions per scenario: 2000 (acceptance is 2000); seed base: 20261105
- scenarios: `linear_n500`, `hetero_n500`, `nonlinear_n200`, `heavytail_n1000`
- `repo`: select on dev+select, refit on that pool, calibrate on the untouched calibration rows (the committed F1 protocol)
- `yk`: pretrain on dev+select, select the smallest split-conformal quantile on calibration, calibrate on the same rows, no correction
- `modsel`: same pretrained models and hold-out, ModSel-CP residual-score union (Liang, Zhu & Barber 2026)

## Anchor: the replay reproduces the committed F1 artifact

| scenario | max abs miscoverage diff | mean width diff |
|---|---:|---:|
| linear_n500 | 0.0e+00 | +0.0e+00 |
| hetero_n500 | 0.0e+00 | +0.0e+00 |
| nonlinear_n200 | 0.0e+00 | +0.0e+00 |
| heavytail_n1000 | 0.0e+00 | +0.0e+00 |

The replay matches the committed per-repetition miscoverage exactly and the committed mean width to floating-point tolerance, so the three protocols are compared on the same draws as the F1 gate.

## Coverage and width

| scenario | protocol | mean miscoverage (se) | upper 95% (cluster) | mean width (se) |
|---|---|---:|---:|---:|
| linear_n500 | repo (F1) | 0.0991 (0.0009) | 0.1007 | 3.676 (0.016) |
| linear_n500 | YK-baseline | 0.0996 (0.0010) | 0.1011 | 3.394 (0.007) |
| linear_n500 | ModSel-CP | 0.0991 (0.0010) | 0.1007 | 3.400 (0.007) |
| hetero_n500 | repo (F1) | 0.0984 (0.0009) | 0.0999 | 6.570 (0.018) |
| hetero_n500 | YK-baseline | 0.1025 (0.0010) | 0.1040 | 6.357 (0.016) |
| hetero_n500 | ModSel-CP | 0.0987 (0.0010) | 0.1003 | 6.445 (0.018) |
| nonlinear_n200 | repo (F1) | 0.0990 (0.0015) | 0.1014 | 4.457 (0.021) |
| nonlinear_n200 | YK-baseline | 0.1062 (0.0015) | 0.1088 | 4.161 (0.015) |
| nonlinear_n200 | ModSel-CP | 0.1003 (0.0015) | 0.1029 | 4.269 (0.018) |
| heavytail_n1000 | repo (F1) | 0.1000 (0.0007) | 0.1011 | 2.895 (0.009) |
| heavytail_n1000 | YK-baseline | 0.1004 (0.0007) | 0.1015 | 2.802 (0.006) |
| heavytail_n1000 | ModSel-CP | 0.1002 (0.0007) | 0.1013 | 2.806 (0.006) |

Simultaneous (max-statistic) 95% upper bound across the four scenarios, computed the same way as the F1 gate but reported here as a diagnostic per protocol:

| protocol | simultaneous upper 95% | <= 0.12? |
|---|---:|---|
| repo (F1) | 0.1016 | yes |
| YK-baseline | 0.1088 | yes |
| ModSel-CP | 0.1029 | yes |

## Paired width differences

Per-repetition width differences, so the draws are paired. A negative difference means the first protocol is narrower.

| scenario | comparison | mean diff | 95% CI | mean relative | 95% CI |
|---|---|---:|---|---:|---|
| linear_n500 | ModSel - repo | -0.2753 | [-0.3036, -0.2468] | -5.39% | [-5.94%, -4.84%] |
| linear_n500 | ModSel - YK | 0.0060 | [0.0056, 0.0069] | +0.18% | [+0.16%, +0.20%] |
| linear_n500 | YK - repo | -0.2813 | [-0.3095, -0.2528] | -5.56% | [-6.11%, -5.01%] |
| hetero_n500 | ModSel - repo | -0.1258 | [-0.1502, -0.1017] | -1.57% | [-1.90%, -1.25%] |
| hetero_n500 | ModSel - YK | 0.0877 | [0.0766, 0.0993] | +1.30% | [+1.14%, +1.47%] |
| hetero_n500 | YK - repo | -0.2136 | [-0.2348, -0.1936] | -2.86% | [-3.13%, -2.59%] |
| nonlinear_n200 | ModSel - repo | -0.1880 | [-0.2236, -0.1532] | -2.71% | [-3.31%, -2.13%] |
| nonlinear_n200 | ModSel - YK | 0.1077 | [0.0947, 0.1212] | +2.35% | [+2.07%, +2.65%] |
| nonlinear_n200 | YK - repo | -0.2957 | [-0.3286, -0.2643] | -4.99% | [-5.51%, -4.51%] |
| heavytail_n1000 | ModSel - repo | -0.0887 | [-0.1013, -0.0763] | -2.38% | [-2.71%, -2.04%] |
| heavytail_n1000 | ModSel - YK | 0.0035 | [0.0023, 0.0050] | +0.11% | [+0.08%, +0.16%] |
| heavytail_n1000 | YK - repo | -0.0922 | [-0.1047, -0.0800] | -2.49% | [-2.82%, -2.16%] |

Pooled over all 4 scenarios (relative difference computed within each repetition, averaged within scenario, then across the scenarios): ModSel-CP is -3.01% relative width against the repository protocol, 95% CI [-3.25%, -2.78%].

## Selection behaviour

| scenario | repo winners | YK winners | mean candidates in ModSel set |
|---|---|---|---:|
| linear_n500 | linear 809, ridge 853, rf 338 | linear 1015, ridge 985 | 1.94 |
| hetero_n500 | linear 791, ridge 827, rf 382 | linear 885, ridge 964, rf 151 | 2.03 |
| nonlinear_n200 | linear 142, ridge 221, rf 1637 | linear 43, ridge 67, rf 1890 | 1.25 |
| heavytail_n1000 | linear 877, ridge 922, rf 201 | linear 950, ridge 1048, rf 2 | 1.96 |

## What this establishes

- The naive-reuse control **undercovers** in `hetero_n500`, `nonlinear_n200`: its mean miscoverage is above alpha by more than two standard errors, which is the selection bias the correction exists for. ModSel-CP is not detectably undercovering in any scenario, so the union correction removes the bias rather than relabelling it.
- ModSel-CP is significantly narrower than the repository protocol in `linear_n500`, `hetero_n500`, `nonlinear_n200`, `heavytail_n1000`: selecting on the calibration quantile targets the width directly, while the repository selects on a pool-side proxy.
- Pooled over the scenarios, ModSel-CP is -3.01% narrower than the repository protocol, 95% CI [-3.25%, -2.78%].

Against the F3 research-upgrade threshold (at least 5% lower paired normalized width, interval excluding zero): the pooled relative difference is -3.01% with 95% CI [-3.25%, -2.78%], so the comparison **does not clear** the 5% bar. This is a comparator result, not an F3 claim; F3 also requires validity diagnostics and an independent review.

## What this does not establish

- It does not change F1's acceptance decision. The repository protocol's own simultaneous bound is reported above and is unchanged by the comparison.
- It does not test ModSel-CP under its own assumptions in the repository's refit-after-selection pipeline: the comparator pretrains on the pool and never refits, so it is a different protocol on the same split, not a drop-in replacement.
- It does not measure sampling error over datasets beyond the 2,000 repetitions per scenario, and the paired intervals are over repetitions only.
- The two selectors do not see the same amount of selection data. The repository ranks candidates on a 20% test inside the dev+select pool (12% of n), while YK and ModSel-CP select on the 20% calibration set. The measured ModSel-CP advantage therefore bundles a different selection rule with more selection data, and is an upper bound on what a pure selection-rule swap would buy.
- It does not test ModSel-CP-LOO or a different candidate family; three candidates with correlated residuals is a small selection problem, which is the regime where selection bias is weakest.

Per-repetition values for all three protocols are stored in the JSON, so every bound and paired difference can be recomputed from the artifact alone.
