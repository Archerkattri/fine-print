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
artifact and README say so. The 0.02 margin over alpha is a tolerance choice,
not a derived quantity; the observed largest scenario mean is 0.099957, so the
procedure is calibrated rather than conservative, and the limit sits about 13
sampling standard errors above the estimate.

Judgement I cannot make: whether 0.02 is the right tolerance for a release
claim. That is a policy decision, and the packet should ask for it explicitly.

## 4. Cross-checks — sound

Bonferroni t (0.102247) and the analytic independent-normal joint bound
(0.101595) both ignore the pairing and pay for it with a wider or equal
interval, which is the correct direction for a conservative cross-check. All
three rules agree the gate passes. A dependence-aware alternative would be a
multivariate-t or a studentized bootstrap; the bootstrap already exploits the
pairing, so a further cross-check would add little.

## 5. Split-conformal implementation — sound with caveat

The gate does not implement the quantile itself: it calls MAPIE 1.5.0
`SplitConformalRegressor.fit` / `conformalize` / `predict_interval`
(`fineprint/diabetes_conformal.py`). The finite-sample rank rule is therefore
MAPIE's, not this repository's, and the gate inherits whatever MAPIE does. The
repository's own rank rule `k = ceil((n + 1)(1 - alpha))`
(`fineprint/modsel.py`) is used by the comparator, not by the gate.

Caveat: `conformal_rank` raises when `k > n`, which happens for calibration
sizes below about 9 at alpha 0.10. The committed runs use calibration sets of
89 to 4,557, so the edge case never triggers, but there is no explicit guard
and a small-calibration caller would get an exception rather than a documented
refusal. This is a code-quality caveat, not an error in the F1 result.

Leakage: fit, calibration and final rows are disjoint index sets from one
permutation per repetition, and final labels are never read before the locked
evaluation.

## 6. ModSel-CP construction — sound

`conformal_rank` computes `k = ceil((n + 1)(1 - alpha))`; `rank_pair` returns
the `(k-1)`-th and `k`-th sorted absolute residuals as `(S_lo, S_hi)`; the
baseline picks the smallest `S_hi` and sets `u` to it; `modsel_candidates`
keeps `{m : S_lo,m <= u}`; and `modsel_covered` tests
`min_m |y - f_m(x)| <= u`, which is the union-coverage event. That matches the
construction described in the packet. The artifact test asserts the ModSel set
contains the YK set pointwise, which is the structural property the union must
have.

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

## 11. Reproducibility — sound, with two limits named

Per-repetition miscoverage is stored for all 2,000 repetitions in each of the
four scenarios, so the bound is recomputable from the artifact alone; the
three re-derivations in `F1-BOUND-AUDIT.md` do that. A second run at the same
seed reproduced the payload element for element (`repetitions-rerun.json`), so
the pipeline is deterministic.

Limits: the recorded runs used an older local stack than `requirements.lock`
(scikit-learn 1.9.0 / joblib 1.5.3 / pandas 3.0.5 versus 1.9.1 / 1.6.0 / 2.3.3),
and the only repetition study uses one seed base. Both are addressed by the
preregistered robustness runs in `F1-ROBUSTNESS-PREREGISTRATION.md`.

## What I could not settle

- Whether a 0.02 margin over alpha is the right release tolerance (question 3).
- Whether MAPIE 1.5.0's conformalize implements the exact rank rule the packet
  describes, and how it behaves when the rank exceeds the calibration size
  (question 5). That needs someone to read MAPIE's source, not this repository.
- Whether the ModSel-CP construction is faithful to Liang, Zhu & Barber (2026)
  beyond the algorithmic description in the packet (question 6).

These three are the reason the packet remains open. Everything else is
instrumented by committed code and committed artifacts.
