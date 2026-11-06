# F1 repetition diagnostic

- alpha: 0.1; acceptance repetitions: 2000; upper-bound limit: 0.12
- run: PILOT (cannot pass)
- seed base: 20261105

| scenario | reps | mean miscoverage | upper 95% (cluster) | upper 95% (binomial) | winners | gate |
|---|---|---|---|---|---|---|
| linear_n500 | 100 | 0.1006 | 0.1073 | 0.6919 | {'linear': 45, 'ridge': 42, 'rf': 13} | not established |
| hetero_n500 | 100 | 0.1018 | 0.1089 | 0.6156 | {'linear': 39, 'ridge': 37, 'rf': 24} | not established |
| nonlinear_n200 | 100 | 0.0925 | 0.1032 | 0.7569 | {'linear': 3, 'ridge': 14, 'rf': 83} | not established |
| heavytail_n1000 | 100 | 0.1080 | 0.1135 | 0.5470 | {'linear': 45, 'ridge': 51, 'rf': 4} | not established |

Repetitions are independent fresh draws; rows inside one repetition
share a fitted procedure and are not independent. The cluster bound
bootstraps repetition-level miscoverage; the binomial column is a
conservative reference. Neither is a substitute for the full
2,000-repetition acceptance run.

