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

Final n~110 -> binomial se ~2.8pp; read coverage accordingly.
