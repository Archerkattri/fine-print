# F1 repetition diagnostic

- alpha: 0.1; acceptance repetitions: 2000; upper-bound limit: 0.12
- run: Run A: locked-stack reproduction (acceptance seeds)
- seed base: 20261105
- simultaneous (max-statistic) 95% upper bound across scenarios: 0.1016 -> pass

| scenario | reps | mean miscoverage | upper 95% (cluster) | P(miscoverage<=alpha) upper 95% | winners | gate |
|---|---|---|---|---|---|---|
| linear_n500 | 2000 | 0.0991 | 0.1007 | 0.6112 | {'linear': 809, 'ridge': 853, 'rf': 338} | pass |
| hetero_n500 | 2000 | 0.0984 | 0.0999 | 0.6236 | {'linear': 791, 'ridge': 827, 'rf': 382} | pass |
| nonlinear_n200 | 2000 | 0.0990 | 0.1014 | 0.6587 | {'linear': 142, 'ridge': 221, 'rf': 1637} | pass |
| heavytail_n1000 | 2000 | 0.1000 | 0.1011 | 0.5715 | {'linear': 877, 'ridge': 922, 'rf': 201} | pass |

Repetitions are independent fresh draws; rows inside one repetition
share a fitted procedure and are not independent. The acceptance
statistic is the simultaneous max-statistic bound above: resampling
repetitions and taking the largest scenario mean gives an approximate
joint 95% bound (bootstrap percentile, 10,000 draws) on the event
that every scenario's mean miscoverage is at most the value.
Per-scenario 95% columns do not substitute for it.
The fourth column bounds P(one repetition's miscoverage <= alpha),
which for a well-calibrated procedure sits near 0.5, so a value near
0.6 is expected, not a failure and not a miscoverage bound.

Per-repetition miscoverage values are stored in this JSON
(`scenarios[].miscoverage_per_rep`, six decimals), so the bound can be
recomputed from the artifact alone; `scripts/audit_f1_bound.py` does
that with independent methods and a different bootstrap seed.

