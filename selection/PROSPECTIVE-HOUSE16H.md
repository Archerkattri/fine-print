# P1 prospective calibration gate

- dataset: house_16H; seed: 7; split sha256: 97a06163d7d462f202a8d7b8162e3ce8909f457d37182af0bb537f6bbffc56f9
- n: {'dev': 11392, 'select': 5696, 'final': 5696}; confidence level: 0.9; coverage floor: 0.87
- dev rank: ['rf', 'ridge', 'linear']; select rank: ['rf', 'ridge', 'linear']
- winner (on select): rf; dev-winner stable: True
- LOCKED FINAL: coverage=0.902 width=79280.1 n_test=5696 (single evaluation)
- ECE baseline (logreg, binarized, dev): 0.2324 n_test=3418

## Dev table

| cand | coverage | mean_width | n_test |
|---|---|---|---|
| linear | 0.907 | 115590.8 | 2279 |
| ridge | 0.900 | 109294.9 | 2279 |
| rf | 0.914 | 85640.0 | 2279 |

## Select table

| cand | coverage | mean_width | n_test |
|---|---|---|---|
| linear | 0.903 | 112988.8 | 1140 |
| ridge | 0.898 | 108084.7 | 1140 |
| rf | 0.896 | 83092.0 | 1140 |

Final n~110 -> binomial se ~2.8pp; read coverage accordingly.
