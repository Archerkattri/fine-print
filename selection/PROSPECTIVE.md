# P1 prospective calibration gate

- dataset: diabetes; seed: 7; split sha256: af17220e2368cccff978d790c8672a16942998b91ec9cb07e61645a9f70667bc
- dataset manifest: {'source': 'scikit-learn', 'dataset': 'diabetes', 'scikit_learn_version': '1.9.1', 'arrays_sha256': '7f1274f20bc8ca8d946bb6f12f022b2bf7e1c6261e6c3c5efe8c337a9239c55b'}
- n: {'dev': 176, 'select': 88, 'calibration': 89, 'final': 89}; confidence level: 0.9; coverage floor: 0.87
- dev rank: ['linear', 'rf', 'ridge']; select rank: ['linear', 'ridge', 'rf']
- winner (on select): linear; dev-winner stable: True
- LOCKED FINAL: coverage=0.933 width=212.5 n_test=89 (single evaluation)
- ECE baseline (logreg, binarized, dev): 0.1745 n_test=53

## Dev table

| cand | coverage | mean_width | n_test |
|---|---|---|---|
| linear | 0.889 | 182.6 | 36 |
| ridge | 0.944 | 196.7 | 36 |
| rf | 0.889 | 192.5 | 36 |

## Select table

| cand | coverage | mean_width | n_test |
|---|---|---|---|
| linear | 0.944 | 222.2 | 18 |
| ridge | 1.000 | 254.0 | 18 |
| rf | 0.944 | 254.5 | 18 |

## Bootstrap CIs (95%, 2000 resamples)

- winner final coverage: 0.933 [0.876, 0.978]
- winner final mean width: 212.5 [212.5, 212.5]

| select cand | width | 95% CI | coverage | 95% CI |
|---|---|---|---|---|
| linear | 222.2 | [222.2, 222.2] | 0.944 | [0.833, 1.000] |
| ridge | 254.0 | [254.0, 254.0] | 1.000 | [1.000, 1.000] |
| rf | 254.5 | [254.5, 254.5] | 0.944 | [0.833, 1.000] |

Note: split-conformal widths are constant across rows within a fixed
fit/calibration split. These row-bootstrap CIs are conditional on that
split; they do not quantify model-selection, calibration, or split
randomness. The across-seed winner table gives a separate view of
selection instability.

## Seed stability (select-split winner per repartition)

| seed | winner | rank |
|---|---|---|
| 7 | linear | linear,ridge,rf |
| 11 | linear | linear,rf,ridge |
| 23 | rf | rf,linear,ridge |
| 42 | linear | linear,ridge,rf |
| 99 | ridge | ridge,linear,rf |

- win counts: {'linear': 3, 'rf': 1, 'ridge': 1} (n_seeds=5)
