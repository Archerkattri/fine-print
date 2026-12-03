# F1 external review packet

Status: **packet prepared, review commissioned by the owner on 28 November 2026.**
This document is for an independent statistician. It states the claim, lists
the artifacts and hashes, summarises the design, and lists the questions the
review should answer. It is not itself a review, and nothing here should be
cited as one. The review should be dated and tied to the commit and artifact
hashes listed below.

## The claim to review

The Fine Print F1 gate asks whether the repository's split-conformal
procedure keeps its nominal marginal coverage on synthetic data. The
preregistered acceptance criterion is: **the simultaneous one-sided 95% upper
bound on mean miscoverage across the four scenarios is at most 0.12, at
alpha = 0.10, with 2,000 independent repetitions per scenario.** The committed
result is **0.101575**, so the gate passes with a margin of 0.018425.

The four scenarios are fixed designs (`linear_n500`, `hetero_n500`,
`nonlinear_n200`, `heavytail_n1000`); they are not a sample from a scenario
population. Each repetition draws a fresh dataset, permutes it into four
disjoint roles (dev / select / calibration / final), ranks candidates on
dev+select, refits the winner, calibrates on calibration rows, and evaluates
once on final rows. The repetition is the independent unit.

A second, explicitly **non-gate** experiment compares three selection
protocols on the same 2,000 draws per scenario: the repository protocol, a
naive-reuse baseline (YK), and ModSel-CP (Liang, Zhu & Barber 2026). Its
claims are narrower and are listed separately below.

## Artifacts

Every file below is stored and checked out with LF line endings
(`.gitattributes`), so these digests are the same on Windows, Linux and in a
downloaded archive. Verify by hashing each file, or with the guard test
`tests/test_packet_hashes.py`.

| file | sha256 | what it contains |
|---|---|---|
| `selection/repetitions.json` | `873dfe57716cafb87b9dd326525b0114a337d019355c0e301258621c62fc9cfa` | 2,000 per-repetition miscoverage values for each of the four scenarios, per-scenario summaries, the simultaneous bound |
| `selection/REPETITIONS.md` | `250b7709ef0fcf4341458f03bec16c2294477fead0f3eba3cf8aa5fbaf596c8e` | rendered report for the gate run |
| `selection/F1-BOUND-AUDIT.md` | `9a047c41bbaaa6877fa32cf6d860f716cb5dafdf3b6e5695ba72660c4e1567eb` | three independent re-derivations of the bound (different-seed bootstrap, Bonferroni t, analytic normal) |
| `selection/modsel-comparison.json` | `f6bba6a3389886da0c6a4ff36d4eff3d734194699202f178f0caf0fc79223253` | per-repetition miscoverage and width for all three protocols |
| `selection/MODSEL-COMPARISON.md` | `5e2776ef836511d49414daa316158ab774c36ec65b7f5f8300c7440a3690371d` | rendered comparator report; exactly `render()` of the JSON |
| `selection/modsel-comparison-manifest.json` | `5d39cbb7b8c0f134488379a737287ee5921b81d9e27c198c0f9bb3742160cbc5` | launch-time provenance for the comparator run |
| `selection/repetitions-manifest.json` | `3ee2dc0a8b76c6555137f7eba7de3dd32fec7d0edd8d87ea7427e2ed6aaf0432` | launch-time provenance for the gate run |
| `selection/repetitions-rerun.json` | `873dfe57716cafb87b9dd326525b0114a337d019355c0e301258621c62fc9cfa` | second run at the same declared seed; payload identical to `repetitions.json` |
| `selection/repetitions-rerun.md` | `17ee4f6e9e9b208099ddc928e42d72ec91e19f05a886c1c0f08896994d710387` | rendered report for the determinism rerun |
| `selection/repetitions-rerun-manifest.json` | `1db645b061c8a67383d517c227ee9bd0517accb4e4f5f652e6182e51fe191762` | launch-time provenance for the determinism rerun |
| `selection/repetitions-locked.json` | `873dfe57716cafb87b9dd326525b0114a337d019355c0e301258621c62fc9cfa` | Run A: locked-stack reproduction; byte-identical to `repetitions.json` |
| `selection/repetitions-locked.md` | `43785c4d77d4c8093e5e1c1ebf54ea396ece891a7f84c6c8b3395ea236354f4d` | rendered Run A report; byte-identical to `REPETITIONS.md` apart from the run label |
| `selection/repetitions-locked-manifest.json` | `ad95020deadaa9ce4dd8d9576543a0ec7cfc0035afaaa933828aad7a625d1b1a` | Run A launch provenance: locked versions, clean tree |
| `selection/repetitions-replication.json` | `baee16ee7bee3435fbce4e1bf8d54fc02a1b42ea111b7cd297592ea4ec1cfd2e` | Run B: independent seed base 20270101, 2,000 repetitions per scenario |
| `selection/repetitions-replication.md` | `152fef348cf0c8386da8f2a82b14159b035d4d8e1267800d9dab5af6b85b79d1` | rendered Run B report |
| `selection/repetitions-replication-manifest.json` | `33f7a9896478e4f1d3da36f3728908890e6a74df5997d2e83946139909c746a5` | Run B launch provenance |
| `selection/f1-robustness-results.json` | `6c0ba1490353243dbc09de9768a5578843755e958f747936f71aad70d2136f1a` | payload comparison (Run A) and replication summary (Run B) |
| `selection/F1-ROBUSTNESS-RESULTS.md` | `a2fdbb58e63d4e4fc94b177f8b078cf558365cad49794d40edcf71a9178beabe` | rendered robustness report |
| `selection/f1-bound-rerun-audit.md` | `b8793c3f0a9e9b4ccdffe508045e03501b0972a207927c7279542f06974809f5` | memo: determinism rerun, the three bound re-derivations, and the recorded environment |
| `selection/SHA256SUMS` | `8dc1cd46379495d66e4c3fc99a2f35dd02a1480ec9c9bbd68dd2e11bf5887ee9` | checksums for the frozen diabetes data payload (inputs; the payload itself is generated locally, not committed) |

The comparator manifest records `dirty: true` at launch (revision `798ec00`,
`source_sha256 6cded315...`, numpy 2.5.3). It describes the launch tree, not
the current `HEAD`; the gate run's own manifest is `repetitions-manifest.json`.
Both are included so the reviewer can see exactly what was run.

The gate manifest also records `dirty: true` as it was launched (revision
`2e5f1ac`, `source_sha256 952628877...`, scikit-learn 1.9.0). That means the
acceptance run was produced with uncommitted changes under `fineprint/` or
`scripts/`; the source digest identifies the exact files even though no commit
carries them. The locked-stack run (Run A, `selection/repetitions-locked.json`)
is a clean rerun that records a commit revision and no dirty flag, and the
payload comparison is recorded in `selection/F1-ROBUSTNESS-RESULTS.md`.

The two preregistered robustness runs are summarized there. Run A reproduced
the acceptance JSON byte for byte under the pinned stack (scikit-learn 1.9.1,
joblib 1.6.0, pandas 2.3.3) from a clean tree. Run B, the independent seed base
20270101, gives a simultaneous bound of 0.101075 and no scenario mean shifts by
more than 1.6 standard errors against the acceptance run. Neither run replaces
the acceptance artifact.

## Design summary

- **Split conformal.** Fit on calibration rows, take the finite-sample
  `ceil((n+1)(1-alpha))`-th smallest absolute residual, evaluate once on final
  rows. MAPIE v1 API; the pinned stack is in `pyproject.toml`.
- **Independence.** Repetitions use consecutive integers into
  `default_rng(seed_base + rep)`, giving independent PCG64 streams. Within a
  repetition, the four roles are disjoint index sets from one permutation.
  Selection never reads calibration or final labels.
- **Acceptance statistic.** For each repetition, compute miscoverage in each
  scenario. Resample repetition indices jointly across the four scenarios
  (they share seeds, so they are paired), take the maximum scenario mean in
  each resample, and use the 95th percentile over 10,000 draws. The stored
  `bound_rule` records this exactly.
- **Cross-checks.** The audit re-derives the bound with a different bootstrap
  seed and 20,000 draws (0.101600), a Bonferroni t bound (0.102247), and an
  analytic independent-normal joint bound (0.101595). The last two ignore the
  pairing and are therefore conservative.
- **Determinism.** A second run at the same declared seed base reproduced the
  per-repetition values exactly, so the pipeline is deterministic; it is not an
  independent replication. The manifests record a local stack slightly older
  than `requirements.lock` (scikit-learn 1.9.0, joblib 1.5.3, pandas 3.0.5
  versus 1.9.1, 1.6.0, 2.3.3), so the lock is not claimed to be the environment
  that produced the numbers. The bound audit depends only on the stored
  per-repetition values, so it is unaffected; the reviewer may wish to check
  this.
- **Comparator.** The same draws are replayed through `repo`, `yk` and
  `modsel`; the replayed `repo` per-repetition values equal
  `repetitions.json` exactly (max absolute difference 0.0). Width differences
  use a stratified bootstrap that resamples repetitions within each fixed
  scenario and averages the scenario means.

## What the gate claim does and does not say

- It bounds the **mean miscoverage of the procedure** across independent
  repetitions, at 95% confidence, jointly over the four scenarios.
- It is not a per-dataset guarantee, not a conditional-coverage claim, not a
  statement about distribution shift, and not a claim about the next dataset.
- The point estimates sit at or just below alpha, so the procedure is
  calibrated rather than conservative; the preregistered 0.12 limit is 0.02
  above alpha and the release claim of 0.105 is 0.005 above it, both well
  outside the sampling error at 2,000 repetitions (about 0.0015 per scenario
  mean, and 0.00071 for the simultaneous statistic itself).

## Comparator claims (separate from the gate)

- Simultaneous 95% upper bounds: `repo` 0.1016, `yk` 0.1088, `modsel` 0.1029.
- `yk` undercovers detectably in `hetero_n500` (mean 0.1025, cluster upper
  0.1040) and `nonlinear_n200` (0.1062, 0.1088); `modsel` does not.
- `modsel` is narrower than `repo` in every scenario; pooled difference
  **-3.01%** (95% CI -3.25% to -2.78%), stratified bootstrap.
- The pooled interval does not reach -5%, so the comparator **does not clear**
  the F3 research-upgrade bar.
- The selectors see different amounts of selection data (12% of n for the
  repository's internal test vs 20% for the calibration-set selectors), so
  the measured gain bundles a different rule with more data and is an upper
  bound on a pure selection-rule swap.

## Questions for the reviewer

Please answer each explicitly, and say where you disagree.

1. **Simultaneous bound.** Is the max-statistic percentile bootstrap over the
   four paired scenario means a valid one-sided 95% simultaneous upper bound
   for this design? Is the resampling unit (repetition index, shared across
   scenarios) correct, and is the percentile rule adequate at 2,000
   repetitions?
2. **Per-scenario cluster bounds.** The per-scenario `cluster_upper_95`
   column uses a cluster bootstrap. Is the cluster definition and the
   one-sided percentile rule correct? Does it account for the finite grid of
   miscoverage values (step `1/n_test`)?
3. **Acceptance criterion.** Is "mean miscoverage at most 0.12 at alpha 0.10"
   a defensible gate, given that it is a statement about the procedure's
   average behaviour rather than a per-dataset guarantee? The 0.12 limit is the
   preregistered gate; the release claim is stated at 0.105 below. Is the gate
   defensible, and is the derivation below sound?

   *Owner decision (3 December 2026).* The preregistered gate stays at 0.12 and
   passed; it is not re-run or re-scored. For the release claim the owner uses a
   tighter tolerance, 0.005 (mean miscoverage at most 0.105), because the same
   artifact clears it under all three bound re-derivations (widest 0.102247) and
   0.105 is the smallest 0.001-grid value that puts the limit at least three
   bootstrap standard errors above that widest bound (0.102247 + 3 x 0.000710 =
   0.104377). The paired bootstrap standard deviation of the simultaneous
   statistic is 0.00071 (10,000 draws, seed 12345). The tightening is post-hoc
   and labelled as such: it cannot loosen the gate, and the preregistered 0.12
   decision remains the recorded acceptance. The reviewer is asked whether this
   derivation is sound.
4. **Cross-checks.** Are the Bonferroni-t and analytic-normal bounds computed
   correctly, and is it right to treat them as conservative because they
   ignore the pairing? Is there a better dependence-aware cross-check?
5. **Split conformal implementation.** Is the finite-sample quantile
   (`ceil((n+1)(1-alpha))`-th smallest absolute residual) implemented
   correctly, including the edge cases where the rank exceeds `n`? Does the
   MAPIE v1 path introduce any leakage or off-by-one error?
6. **ModSel-CP construction.** Is the union construction faithful to Liang,
   Zhu & Barber (2026), specifically `k = ceil((n+1)(1-alpha))`, `S_lo` /
   `S_hi` as the `(k-1)`-th and `k`-th sorted absolute residuals,
   `u = min S_hi`, and the competing set `{m : S_lo,m <= u}`? Is the coverage
   event `min_m |y - f_m(x)| <= u` the right one for the union?
7. **Comparator inference.** Is the paired/stratified bootstrap for the width
   differences valid (resampling repetitions within each fixed scenario, then
   averaging scenario means)? Are the paired per-scenario intervals and the
   pooled interval internally consistent?
8. **YK undercoverage.** Is the claim that YK undercovers "detectably"
   supported by the cluster upper bounds and the two-standard-error rule? Is
   the same rule applied consistently across scenarios?
9. **Comparator confounds.** Is the "upper bound on a pure selection-rule
   swap" caveat correct and sufficient, given the 12% vs 20% selection-data
   asymmetry and the pretrain-never-refit difference? Are there other
   confounds the report should name?
10. **Multiplicity.** The comparator reports four scenario-level claims plus
    a pooled claim for each of several metrics. Is any multiplicity adjustment
    needed for those claims, or is the per-claim interval presentation
    adequate given that they are diagnostics, not gates?
11. **Reproducibility.** Do the stored per-repetition arrays, seeds and
    manifests suffice to reproduce every reported number? Are the pinned
    versions (numpy, MAPIE, scikit-learn) recorded where they matter?
12. **Anything else.** Is there a failure mode, leakage path or
    misinterpretation that the packet does not name?

## Reproduction

```bash
git clone https://github.com/Archerkattri/fine-print.git
cd fine-print
git checkout <commit recorded in the review request>
python -m pip install -e ".[test]"
python -m pytest tests/ -q                     # 54 tests at the time of writing
python scripts/audit_f1_bound.py               # re-derive the bound; exit 0
python scripts/f1_modsel_comparison.py --render-only   # markdown from JSON
```

`scripts/run_repetitions.py` regenerates the gate artifact (2,000 repetitions
per scenario, scenarios run sequentially). Expect a long run: tens of minutes to
a few hours depending on the machine. The manifest records the start time and
the environment, not the duration.
`scripts/f1_modsel_comparison.py` regenerates the comparator artifact without
`--render-only`.

## Review logistics

- The reviewer needs no private data: the scenarios are synthetic, and the
  separate house_16H study uses a public OpenML dataset with recorded hashes.
- A useful sign-off is a short statement listing what was checked, the
  commands run, any numerical discrepancies, and any claims the reviewer
  would narrow or withdraw. A disagreement on the comparator is not a gate
  failure; a disagreement on the simultaneous bound is.
- The review should be dated and tied to the commit and artifact hashes above.

## Maintainer source verification (not an independent review)

Two questions were answered by reading upstream source after this packet was
written. The answers are recorded here so a reviewer can check them rather than
redo them; they are not a substitute for the reviewer's own judgement.

- **Question 5.** Installed MAPIE 1.5.0 computes the split-conformal level as
  `ceil((1-alpha)(n_calib+1))/n_calib`, clips it to `[0, 1]`, and takes
  `np.nanquantile(..., method="lower")` of the absolute residuals
  (`mapie/utils.py`, `_compute_regression_quantile`, lines 749-837; symmetric
  path at `mapie/conformity_scores/regression.py`, lines 464-469). With
  `k = ceil((n+1)(1-alpha))` that is the `k`-th smallest residual, the same
  rank in this packet. When `k > n` (calibration size 8 or fewer at
  alpha 0.10) MAPIE clips the level to 1 and returns the maximum residual
  instead of raising. The committed runs use calibration sets of 89 to 4,557,
  so the edge case is not exercised.
- **Question 6.** The construction matches the authors' reference code,
  `mtds_func_residual.py` in `RuitingL/ModSel-CP`: `k = ceil((n+1)(1-alpha))`,
  `S[:,0] = sort(|resid|)[k-2]`, `S[:,1] = sort(|resid|)[k-1]`,
  `u = min(S[:,1])`, candidate set `{m : S[:,0] - u <= 0}`, coverage event
  `min_m |y - f_m(x)| <= u`. Both implementations use the paper's upper bound
  (Theorem 3.2) as the implemented set, which the paper describes as an outer
  approximation, so the set is conservative rather than anti-conservative.

The full internal write-up, including the ten questions it judges settled or
settled with a caveat, and the one policy question the owner settled on
2 December 2026, is `selection/F1-INTERNAL-ADVERSARIAL-REVIEW.md`.
