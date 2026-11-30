# F1 robustness preregistration

Status: **preregistered before generation.** Nothing in this document reports a
result. It fixes two robustness runs, the seeds, the environment, and the
decision rules in advance, so that neither run can be steered after the fact.

These runs do **not** change the F1 gate. The acceptance run stays
`selection/repetitions.json` (bound 0.101575, limit 0.12, 2,000 repetitions per
scenario, seed base 20261105). Both runs below are labelled robustness checks
and are reported as such wherever they are cited.

## Why two runs

The committed F1 evidence leaves two gaps that this repository has been stating
as limitations:

1. **The lock was never shown to reproduce the committed numbers.** The
   manifests record joblib 1.5.3, pandas 3.0.5, scikit-learn 1.9.0, while
   `requirements.lock` pins 1.6.0, 2.3.3, 1.9.1. Whether the pinned stack gives
   the same per-repetition values is untested.
2. **The only repetition study uses one seed base.** A second determinism run at
   the same seed reproduced the artifact exactly, which shows determinism, not
   independence.

## Run A: locked-stack reproduction

- environment: fresh virtual environment built from `requirements.lock`, plus
  the package installed with `--no-deps`; the manifest must record the locked
  versions.
- seeds: **unchanged**, `--seed-base 20261105`, `--reps 2000`.
- output: `selection/repetitions-locked.json`,
  `selection/repetitions-locked.md`,
  `selection/repetitions-locked-manifest.json`.
- expected outcome: the payload equals `selection/repetitions.json` element for
  element, because the procedure is deterministic given seeds and data.
- decision rule: if any per-repetition value differs, record the divergence
  (count, magnitude, which scenario) and treat the lock as not reproducing the
  committed artifact. Do **not** replace the acceptance artifact and do not
  adjust the gate. A divergence would be a provenance finding, not a gate
  failure.

## Run B: independent-seed replication

- environment: the same locked environment as Run A, so the only changed factor
  is the seed.
- seeds: `--seed-base 20270101`, `--reps 2000`. This seed base is fixed here,
  before generation, and is not searched.
- output: `selection/repetitions-replication.json`,
  `selection/repetitions-replication.md`,
  `selection/repetitions-replication-manifest.json`.
- reported quantities: the per-scenario mean miscoverage and the simultaneous
  max-statistic 95% upper bound, computed by the same rule
  (`bound_rule` in the artifact), against the same 0.12 limit.
- decision rule: report the bound and its relation to 0.12 exactly as measured.
  If it exceeds 0.12, that is recorded as a robustness finding and the
  acceptance decision is **unchanged**, because the acceptance run was the
  preregistered one. It is not permitted to swap seeds and call the better run
  the acceptance run.

## What would count as a problem

- Run A: any per-repetition divergence, any different bound, or a manifest that
  does not show the locked versions.
- Run B: a bound above 0.12 (recorded, not hidden), or a systematic shift in
  per-scenario means large relative to the standard error, which would suggest
  the procedure's calibration depends on the seed block.
- Either run: a failure to reproduce the declared scenario definitions or
  repetition count.

## Reproduction

```bash
python -m venv .venv-locked
. .venv-locked/bin/activate          # Windows: .venv-locked\Scripts\activate
python -m pip install -r requirements.lock
python -m pip install -e . --no-deps

# Run A
python scripts/run_repetitions.py --reps 2000 --seed-base 20261105 \
  --out selection/repetitions-locked.json \
  --md selection/repetitions-locked.md \
  --manifest selection/repetitions-locked-manifest.json

# Run B
python scripts/run_repetitions.py --reps 2000 --seed-base 20270101 \
  --out selection/repetitions-replication.json \
  --md selection/repetitions-replication.md \
  --manifest selection/repetitions-replication-manifest.json
```
