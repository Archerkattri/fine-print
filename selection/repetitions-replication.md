# F1 repetition diagnostic

- alpha: 0.1; acceptance repetitions: 2000; upper-bound limit: 0.12
- run: Run B: independent seed base
- seed base: 20270101
- simultaneous (max-statistic) 95% upper bound across scenarios: 0.1011 -> pass

| scenario | reps | mean miscoverage | upper 95% (cluster) | P(miscoverage<=alpha) upper 95% | winners | gate |
|---|---|---|---|---|---|---|
| linear_n500 | 2000 | 0.0992 | 0.1007 | 0.6147 | {'linear': 771, 'ridge': 894, 'rf': 335} | pass |
| hetero_n500 | 2000 | 0.0986 | 0.1001 | 0.6162 | {'linear': 781, 'ridge': 818, 'rf': 401} | pass |
| nonlinear_n200 | 2000 | 0.0959 | 0.0982 | 0.6745 | {'linear': 160, 'ridge': 218, 'rf': 1622} | pass |
| heavytail_n1000 | 2000 | 0.0998 | 0.1009 | 0.5879 | {'linear': 836, 'ridge': 933, 'rf': 231} | pass |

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

