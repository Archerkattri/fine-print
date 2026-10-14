# P1 prospective calibration gate

- dataset: house_16H; seed: 7; split sha256: 26f69ab5057760255369bcc2f5df109e75e2664240dc724eaa8441632cb50b35
- dataset manifest: {'name': 'house_16H', 'source': 'OpenML', 'data_id': 574, 'version': 1, 'openml_md5': 'f91f984acadd75e0c1400aaadcb94c35', 'sha256_download_bytes': '5d0788e492b59aa7cc87b79927f2b747346a6ed88d9424796fc2349ebd5cb0f7', 'licence': 'Public'}
- n: {'dev': 9113, 'select': 4557, 'calibration': 4557, 'final': 4557}; confidence level: 0.9; coverage floor: 0.87
- dev rank: ['rf', 'ridge', 'linear']; select rank: ['rf', 'ridge', 'linear']
- winner (on select): rf; dev-winner stable: True
- LOCKED FINAL: coverage=0.905 width=78904.0 n_test=4557 (single evaluation)
- ECE baseline (logreg, binarized, dev): 0.2355 n_test=2734

## Dev table

| cand | coverage | mean_width | n_test |
|---|---|---|---|
| linear | 0.899 | 113896.8 | 1823 |
| ridge | 0.899 | 107793.9 | 1823 |
| rf | 0.899 | 83608.0 | 1823 |

## Select table

| cand | coverage | mean_width | n_test |
|---|---|---|---|
| linear | 0.877 | 116497.2 | 912 |
| ridge | 0.880 | 105320.9 | 912 |
| rf | 0.928 | 99484.0 | 912 |

## Bootstrap CIs (95%, 2000 resamples)

- winner final coverage: 0.905 [0.897, 0.914]
- winner final mean width: 78904.0 [78904.0, 78904.0]

| select cand | width | 95% CI | coverage | 95% CI |
|---|---|---|---|---|
| linear | 116497.2 | [116497.2, 116497.2] | 0.877 | [0.856, 0.898] |
| ridge | 105320.9 | [105320.9, 105320.9] | 0.880 | [0.859, 0.900] |
| rf | 99484.0 | [99484.0, 99484.0] | 0.928 | [0.910, 0.944] |

Note: split-conformal widths are constant across rows within a fixed
fit/calibration split. These row-bootstrap CIs are conditional on that
split; they do not quantify model-selection, calibration, or split
randomness. The across-seed winner table gives a separate view of
selection instability.

## Seed stability (select-split winner per repartition)

| seed | winner | rank |
|---|---|---|
| 7 | rf | rf,ridge,linear |
| 11 | rf | rf,ridge,linear |
| 23 | rf | rf,ridge,linear |
| 42 | rf | rf,ridge,linear |
| 99 | rf | rf,ridge,linear |

- win counts: {'rf': 5} (n_seeds=5)
