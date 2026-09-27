# P1 prospective calibration gate

- dataset: diabetes; seed: 7; split sha256: 278322a290b161565505d78a5e28a085c5ca794cd648cd8a86971a23d6e9c9e0
- n: {'dev': 221, 'select': 110, 'final': 111}; confidence level: 0.9; coverage floor: 0.87
- dev rank: ['ridge', 'linear', 'rf']; select rank: ['rf', 'ridge', 'linear']
- winner (on select): rf; dev-winner stable: False
- LOCKED FINAL: coverage=0.892 width=206.4 n_test=111 (single evaluation)
- ECE baseline (logreg, binarized, dev): 0.1974 n_test=67

## Dev table

| cand | coverage | mean_width | n_test |
|---|---|---|---|
| linear | 1.000 | 217.8 | 45 |
| ridge | 0.956 | 195.2 | 45 |
| rf | 0.978 | 227.7 | 45 |

## Select table

| cand | coverage | mean_width | n_test |
|---|---|---|---|
| linear | 0.864 | 176.7 | 22 |
| ridge | 1.000 | 256.5 | 22 |
| rf | 1.000 | 244.0 | 22 |

## Bootstrap CIs (95%, 2000 resamples)

- winner final coverage: 0.892 [0.829, 0.946]
- winner final mean width: 206.4 [206.4, 206.4]

| select cand | width | 95% CI | coverage | 95% CI |
|---|---|---|---|---|
| linear | 176.7 | [176.7, 176.7] | 0.864 | [0.727, 1.000] |
| ridge | 256.5 | [256.5, 256.5] | 1.000 | [1.000, 1.000] |
| rf | 244.0 | [244.0, 244.0] | 1.000 | [1.000, 1.000] |

Note: split-conformal widths are constant across rows (one quantile
shift), so within-test width CIs are points by construction. Selection
uncertainty lives in the coverage CIs (wide at n=22, tight at n=2848)
and in the across-split rank (in)stability above.

## Seed stability (select-split winner per repartition)

| seed | winner | rank |
|---|---|---|
| 7 | rf | rf,ridge,linear |
| 11 | rf | rf,linear,ridge |
| 23 | linear | linear,ridge,rf |
| 42 | linear | linear,rf,ridge |
| 99 | linear | linear,ridge,rf |

- win counts: {'rf': 2, 'linear': 3} (n_seeds=5)
