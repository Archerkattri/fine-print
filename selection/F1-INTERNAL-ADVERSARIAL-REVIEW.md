# F1 internal adversarial review

Status: **internal re-analysis by the repository author's tooling, not an
independent review.** It answers the eleven questions in
`EXTERNAL-REVIEW-PACKET.md` from the committed code and artifacts, says where
the evidence is only instrumented rather than proved, and marks the questions
that genuinely need a statistician. It must never be cited as an external
review, and the packet stays open until a named reviewer signs it.

Verdicts use three labels:

- **sound** — the implementation matches the stated rule and the artifact
  supports it; I found no error.
- **sound with caveat** — correct for this design, but the guarantee is weaker
  than the wording could suggest.
- **open** — needs an independent judgement; I state what I checked and what I
  cannot settle.

## 1. Simultaneous bound — sound

`simultaneous_upper_bound` draws one index vector per bootstrap replicate and
takes the maximum scenario mean across the four arrays at those indices
(`fineprint/repetitions.py`). Resampling the repetition index jointly is the
right unit because repetition `i` uses seed `seed_base + i` in every scenario,
so the four means are paired, not independent. The quantile is the 95th
percentile of 10,000 maxima, one-sided. Re-deriving with a different seed and
20,000 draws gives 0.101600 against the stored 0.101575, which is bootstrap
noise, not a discrepancy.

Caveat: a percentile bootstrap of a maximum of four means is asymptotic, not
exact. At 2,000 repetitions per scenario the means are close to normal, so the
approximation is good, but the number is approximate at the third decimal. The
gate margin is 0.018, which is an order of magnitude larger than the bootstrap
error, so the decision does not turn on it.

## 2. Per-scenario "cluster" bounds — sound with caveat

`cluster_upper_bound` resamples repetitions and takes the one-sided percentile
of the resampled means. Despite the name there is no separate cluster level:
the repetition is both the independent unit and the resampling unit, which is
correct here, because rows inside a repetition share one fitted procedure and
are therefore not independent.

Caveat: the name is misleading and should be renamed, and the method does not
model the discrete grid of miscoverage values (step `1/n_test`). At
`n_test` in the hundreds to thousands the discreteness is small relative to the
bootstrap spread, so the bound is usable as a diagnostic. It is not the
acceptance statistic, and it is not presented as one.

## 3. Acceptance criterion — sound, with a scope limit stated

"Mean miscoverage at most 0.12 at alpha 0.10, simultaneously over four fixed
scenarios" is a statement about the average behaviour of the procedure across
repetitions. It is not a per-dataset or conditional-coverage claim, and the
artifact and README say so. The 0.12 limit is a tolerance choice, not a derived
quantity; the observed largest scenario mean is 0.099957, so the procedure is
calibrated rather than conservative. The release claim uses a tighter,
derived tolerance, given below.

Owner decision (3 December 2026): the preregistered gate stays at 0.12 and
passed, and is not re-scored. For the release claim the tolerance is 0.005
(mean miscoverage at most 0.105), the smallest 0.001-grid value that puts the
limit at least three bootstrap standard errors above the widest of the three
bound re-derivations: 0.102247 + 3 x 0.000710 = 0.104377. The bootstrap
standard deviation of the simultaneous statistic is 0.00071 (10,000 paired
draws, seed 12345). The tightening is post-hoc and labelled as such; it cannot
loosen the gate, and the preregistered decision remains the recorded
acceptance. The reviewer is asked whether that derivation is sound.

## 4. Cross-checks — sound

Bonferroni t (0.102247) and the analytic independent-normal joint bound
(0.101595) both ignore the pairing and pay for it with a wider or equal
interval, which is the correct direction for a conservative cross-check. All
three rules agree the gate passes. A dependence-aware alternative would be a
multivariate-t or a studentized bootstrap; the bootstrap already exploits the
pairing, so a further cross-check would add little.

## 5. Split-conformal implementation — sound, rank rule verified in source

The gate does not implement the quantile itself: it calls MAPIE 1.5.0
`SplitConformalRegressor.fit` / `conformalize` / `predict_interval`
(`fineprint/diabetes_conformal.py`, default symmetric conformity score). The
finite-sample rank rule is therefore MAPIE's, not this repository's.

I read the installed MAPIE 1.5.0 source to settle what the packet could only
describe. `conformity_scores/regression.py` lines 464-469 set
`alpha_ref = 1 - alpha` for the symmetric path and call
`_compute_regression_quantile`. That function (`utils.py` lines 749-837)
computes `ceil(alpha_ref * (n_calib + 1)) / n_calib`, clips the level to
`[0, 1]`, and takes `np.nanquantile(..., method="lower")` of the absolute
residuals. For level `q`, `method="lower"` returns the element at zero-based
index `ceil(q * n) - 1`; with `q = k / n` and `k = ceil((n + 1)(1 - alpha))`
that is the `k`-th smallest residual. This is exactly the split-conformal rank
rule in the packet.

The edge case differs from the repository's own helper in a benign direction:
when `k > n` (calibration sizes of 8 or fewer at alpha 0.10), MAPIE clips the
level to 1 and returns the maximum residual, a conservative interval, rather
than raising. The repository's `conformal_rank` (`fineprint/modsel.py`) raises
instead, but that helper belongs to the comparator and the committed runs use
calibration sets of 89 to 4,557, so neither behaviour is exercised.

Limit: this is a source inspection by the author's tooling, not an independent
audit of MAPIE. It establishes what 1.5.0 does; it does not certify that MAPIE
is correct.

Leakage: fit, calibration and final rows are disjoint index sets from one
permutation per repetition, and final labels are never read before the locked
evaluation.

## 6. ModSel-CP construction — sound, matched to the authors' reference code

`conformal_rank` computes `k = ceil((n + 1)(1 - alpha))`; `rank_pair` returns
the `(k-1)`-th and `k`-th sorted absolute residuals as `(S_lo, S_hi)`; the
baseline picks the smallest `S_hi` and sets `u` to it; `modsel_candidates`
keeps `{m : S_lo,m <= u}`; and `modsel_covered` tests
`min_m |y - f_m(x)| <= u`, which is the union-coverage event. That matches the
construction described in the packet.

I also compared it against the authors' own reference implementation,
`mtds_func_residual.py` in `RuitingL/ModSel-CP` (the repository linked from
arXiv:2408.07066). Their `ModSel_res` sets `S[m,0] = sort(|resid|)[k-2]` and
`S[m,1] = sort(|resid|)[k-1]`, takes `u = min(S[:,1])`, filters models with
`S[:,0] - u <= 0`, and covers when `min_m |y_test - f_m(x_test)| <= u`. That is
the same three steps, with the same rank, the same filter and the same
coverage test. Their interval is the union of `[f_m(x) - u, f_m(x) + u]` over
the retained models, which is what `union_length` computes here.

Two scope notes, both stated in the paper and in the packet. The paper's
`ModSel-CP` set is the full-conformal object; the reference code and this
repository both use the paper's upper bound (Theorem 3.2 / Eq. 15) as the
implemented set, which the paper describes as an outer approximation used for
computational efficiency. That makes the implemented set conservative, not
anti-conservative. And the construction is only valid under exchangeability,
which the F1 design satisfies by construction.

## 7. Comparator inference — sound with caveat

Width differences resample repetitions within each fixed scenario and average
the scenario means, which respects the fixed-design structure: scenarios are
not a sample, so they must not be resampled. The paired per-scenario intervals
and the pooled interval are computed from the same draws, so they are
internally consistent. Pooled -3.01% with 95% CI -3.25% to -2.78%.

Caveat: the pooled interval is an average over four deliberately different
designs, so it describes this set of scenarios, not a scenario population.

## 8. YK undercoverage — sound with caveat

The two-standard-error rule is applied uniformly across scenarios, and the
report names the scenarios where YK's interval excludes alpha. That is a
detectable undercoverage claim at the stated level, made per scenario and
reported as such.

Caveat: "detectable" here means the cluster upper bound falls below alpha, not
that a formal test was run. No multiplicity adjustment is applied across the
four scenarios, so a single-scenario detection is weaker evidence than it
looks. The report says the comparison is diagnostic, which is the right
framing.

## 9. Comparator confounds — sound

The "upper bound on a pure selection-rule swap" caveat is correct: the
repository protocol selects on a 12% internal test split while the calibration
set selectors use 20%, so the measured gain bundles a different rule with more
selection data, and the pretrain-never-refit difference is a second confound.
Both are named. A third confound worth naming: the comparator's candidates are
fitted once and reused across repetitions, while the repository protocol refits
per repetition, so the two arms do not share a fitting budget.

## 10. Multiplicity — sound for diagnostics

The comparator reports four scenario-level claims and a pooled claim per
metric. They are labelled diagnostics, not gates, and no decision is taken from
any single one. Under that framing, per-claim intervals without a family-wise
adjustment are adequate. If any of these numbers were promoted to a gate, the
four scenario claims would need a simultaneous bound, exactly as F1 has.

## 11. Reproducibility — sound; the two named limits are now measured

Per-repetition miscoverage is stored for all 2,000 repetitions in each of the
four scenarios, so the bound is recomputable from the artifact alone; the
three re-derivations in `F1-BOUND-AUDIT.md` do that. A second run at the same
seed reproduced the payload element for element (`repetitions-rerun.json`), so
the pipeline is deterministic.

Limits: the recorded runs used an older local stack than `requirements.lock`
(scikit-learn 1.9.0 / joblib 1.5.3 / pandas 3.0.5 versus 1.9.1 / 1.6.0 / 2.3.3),
and the only repetition study used one seed base.

One provenance detail the reviewer will see: `selection/repetitions-manifest.json`
records `code.dirty: true`, so the acceptance run was launched with uncommitted
changes under `fineprint/` or `scripts/`. The manifest's `source_sha256` pins
the exact sources; the commit does not.

Both limits were addressed by the preregistered robustness runs
(`F1-ROBUSTNESS-PREREGISTRATION.md`, results in `F1-ROBUSTNESS-RESULTS.md`):
Run A reproduced the acceptance JSON byte for byte on the pinned stack from a
clean tree, and Run B, an independent seed base 20270101, gave a simultaneous
bound of 0.101075 with no scenario mean shifted by more than 1.6 standard
errors. Neither run replaces the acceptance artifact.

## What the owner settled

- The tolerance over alpha (question 3). Owner decision, 3 December 2026: the
  preregistered 0.12 gate stands and passed; the release claim uses a derived
  0.005 tolerance (0.105), the tightest 0.001-grid value with three bootstrap
  standard errors of headroom above the widest cross-check. Reasoning in
  section 3.

That was the only question the internal review could not answer. Question 5 is
answered from the installed MAPIE 1.5.0 source (section 5) and question 6 from
the authors' reference implementation (section 6). Both are source inspections
by the author's tooling, not independent audits, so a reviewer should still
confirm them, but they no longer need to be answered from scratch.

The packet therefore has no open engineering question. The independent review
is still outstanding: it is a signature from a named statistician, not a
missing analysis.
