# fine-print — Lean contracts + calibration (P1)

**What it does:** two halves with one discipline (prove it or measure it).

1. **Budget-ledger contracts** (Lean 4, mathlib-free, CI-enforced): total /
   balance / credit / debit with machine-checked conservation —
   `total_credit`, `total_debit`, `debit_sender_balance`. Debit takes a
   sufficiency proof, so overspend is unrepresentable (no silent no-op).
   A Rust crate mirrors the ledger as executable contracts, preflights
   transfers so overflow cannot leave a partial debit, and accumulates totals
   in `i128` rather than overflowing the per-account `i64` balance type.
2. **Calibration selection** (MAPIE, application only — zero method
   novelty): split-conformal intervals, LTT risk control, FWER checks,
   and a prospective dev/select/calibration/final protocol that picks a
   conformal variant on select data, calibrates on untouched labels, and
   evaluates it ONCE on locked final data.

**What it does NOT claim:** no CP/LTT/FWER method novelty; no benchmark
claims off probcal numbers; calibration ranks at diabetes-N are
unstable (measured, reported as a finding).

## Layout

- `contracts/` — Lake project: `Contracts/Ledger.lean` (proofs),
  axiom-audit clean (`propext` + `Quot.sound` only), no sorry
- `rust-contracts/` — executable ledger mirror (`cargo check --locked`)
- `fineprint/diabetes_conformal.py` — split-conformal core (MAPIE v1 API)
- `fineprint/ltt_diabetes.py` — LTT FPR control + synthetic FWER
- `fineprint/prospective.py` — prospective gate (dev/select/calibration/final ranks,
  locked final, bootstrap CIs, ECE baseline)
- `fineprint/openml_house.py` — the ONE OpenML set (house_16H, hashed)
- `selection/` — SHA256SUMS, HASHES.md, OPENML.md, PROSPECTIVE[-HOUSE16H].md
- `audit-logs/` — axiom-audit JSON (latest covers all seven public
  declarations, including `total_transfer`); `docs/LEDGER-CONTRACT.md` —
  Lean/Rust divergence and open decisions; `scripts/` — hash, report and
  axiom-manifest runners
- `tests/` — research/data-integrity and release-gate checks (LTT/FWER, prospective, OpenML)

## Results (selection/)

- Diabetes: four disjoint roles (176 dev / 88 select / 89 calibration / 89
  final); locked-final empirical coverage 0.933 (95% row-bootstrap CI
  0.876–0.978). The small final sample makes this a diagnostic, not a guarantee.
- house_16H: four disjoint roles (9,113 / 4,557 / 4,557 / 4,557); locked-final
  empirical coverage 0.905 (95% row-bootstrap CI 0.897–0.914). The CI is
  conditional on the fixed split and does not quantify split/model-selection
  uncertainty. Dataset and split hashes are recorded in `selection/`.
- LTT selects valid FPR thresholds; synthetic FWER controlled
- F1 repetition study (2,000 independent draws per scenario, `selection/REPETITIONS.md`):
  mean miscoverage 0.098–0.100 with per-scenario one-sided 95% bootstrap upper
  bounds 0.100–0.101 at alpha 0.10 across linear, heteroscedastic, nonlinear and
  heavy-tailed scenarios — inside the preregistered 0.12 limit. The simultaneous
  max-statistic bound is reported alongside them. This checks the implementation's
  marginal miscoverage on synthetic data; it is not a proof of the finite-sample
  0.10 guarantee for arbitrary data.

## Run

```bash
# Lean (CI also runs leanchecker + axiom-audit)
cd contracts && lake build
# Rust (Cargo.lock is authoritative; any target dir works)
cd rust-contracts && cargo check --locked
# Calibration (Python >= 3.12; pinned stack comes from pyproject.toml)
python -m venv .venv
. .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -e .[test]
python -m pytest tests/ -q
python scripts/run_prospective_calibration.py --dataset house_16H
python scripts/run_repetitions.py --reps 100     # F1 pilot; a pilot cannot pass
python scripts/lean_axiom_audit.py               # regenerate the axiom manifest
```

Pins: Lean v4.34.0, elan, rustc 1.98.1, `mapie==1.5.0` (+ sklearn 1.9.1 /
numpy 2.5.3 / scipy 1.18.1 / joblib 1.6.0). `requirements.lock` freezes the
resolved transitive graph. Mathlib-free (CI-enforced).
LTT cite: Ann. Appl. Stat. 19(2), 2025, DOI 10.1214/24-AOAS1998.
Spec: V4 P1 final (research repo).
