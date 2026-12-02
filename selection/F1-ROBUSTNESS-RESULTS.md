# F1 robustness results

Status: **robustness checks, not the acceptance run.** The acceptance artifact remains `selection/repetitions.json`, and its decision is unchanged. Both runs were preregistered in `selection/F1-ROBUSTNESS-PREREGISTRATION.md` before generation.

## Run A: locked-stack reproduction

- environment: Python 3.12.10, scikit-learn 1.9.1, joblib 1.6.0, pandas 2.3.3, MAPIE 1.5.0
- code: revision `11b566b955e0c7a242cde083995bae0ddc0a2212`, dirty: False
- payload identical to the acceptance artifact: **yes** (0 differences)
- bound: acceptance 0.101575, locked 0.101575

| scenario | reps | differing | max abs difference |
|---|---:|---:|---:|
| heavytail_n1000 | 2000 | 0 | 0 |
| hetero_n500 | 2000 | 0 | 0 |
| linear_n500 | 2000 | 0 | 0 |
| nonlinear_n200 | 2000 | 0 | 0 |

## Run B: independent-seed replication

- seed base: 20270101 (fixed in the preregistration)
- environment: Python 3.12.10, scikit-learn 1.9.1, joblib 1.6.0, pandas 2.3.3
- code: revision `11b566b955e0c7a242cde083995bae0ddc0a2212`, dirty: False
- simultaneous 95% upper bound: **0.101075** against limit 0.12: below

| scenario | acceptance mean | replication mean | shift | shift / SE |
|---|---:|---:|---:|---:|
| heavytail_n1000 | 0.099957 | 0.099800 | -0.000157 | -0.16 |
| hetero_n500 | 0.098405 | 0.098570 | +0.000165 | +0.13 |
| linear_n500 | 0.099120 | 0.099170 | +0.000050 | +0.04 |
| nonlinear_n200 | 0.098975 | 0.095863 | -0.003112 | -1.52 |

## Reading

Run A reproduced every compared field element for element, so the locked stack reproduces the committed acceptance artifact. The earlier determinism rerun ran on the older local stack; this is the first reproduction on the pinned stack, and it is a clean checkout rather than a dirty tree.
Run B's bound is below the 0.12 limit. That is consistent with the acceptance decision but does not replace it: the acceptance run is the preregistered one, and this run is reported as a replication check on a second seed block.

## Limits

- Both runs use the same machine, OS and code as each other; Run B changes only the seed base. Neither run is external validation.
- Run A shows the pinned stack reproduces this artifact, not that any other stack would.
- The per-scenario shift is reported in standard errors for orientation. The preregistration does not define a formal test for it, so no p-value is claimed.

