# fine-print — Lean Contracts + Calibration

**Two halves with one discipline: prove it or measure it.**

1. **Budget-ledger contracts** (Lean 4, mathlib-free, CI-enforced): total /
   balance / credit / debit with machine-checked conservation — `total_credit`,
   `total_debit`, `debit_sender_balance`. Debit takes a sufficiency proof, so
   overspend is unrepresentable (no silent no-op). A Rust crate mirrors the
   ledger as executable contracts, preflights transfers so overflow cannot leave
   a partial debit, and accumulates totals in `i128` rather than overflowing
   the per-account `i64` balance type.
2. **Calibration selection** (MAPIE, application only — zero method novelty):
   split-conformal intervals, LTT risk control, FWER checks, and a prospective
   dev/select/calibration/final protocol that picks a conformal variant on
   select data, calibrates on untouched labels, and evaluates it ONCE on locked
   final data.

---

## What it does NOT claim

- No CP/LTT/FWER method novelty.
- No benchmark claims off probcal numbers.
- Calibration ranks at diabetes-N are unstable (measured, reported as a finding).
- F1 repetition study checks marginal miscoverage on synthetic data; it is
  not a proof of the finite-sample 0.10 guarantee for arbitrary data.

## Key Results

| Study | Result |
|---|---|
| **F1 calibration (diabetes)** | Locked-final coverage 0.933 (95% row-bootstrap CI 0.876–0.978). Four disjoint roles (176/88/89/89). Diagnostic, not a guarantee. |
| **F1 calibration (house_16H)** | Locked-final coverage 0.905 (95% row-bootstrap CI 0.897–0.914). Four disjoint roles (9,113/4,557/4,557/4,557). CI conditional on fixed split. |
| **F1 repetition study** | Mean miscoverage 0.098–0.100 at α=0.10 across 4 scenarios; simultaneous 95% bound 0.1016 (limit 0.12). 2,000 reps per scenario. |
| **F1 comparator (ModSel-CP)** | 3.01% narrower than repository protocol (95% CI 2.78–3.25%); simultaneous bound 0.1029. Comparator experiment, not a gate change. |
| **LTT** | Selects valid FPR thresholds; synthetic FWER controlled. |
| **Ledger (Lean 4)** | Axiom-audit clean (`propext` + `Quot.sound` only, no sorry). All 20 public declarations covered. |
| **Ledger (Rust)** | Preflight transfer, i128 totals, 13 boundary tests (i64 limits, u64 amounts, absent accounts, self-transfer, zero, repeats, conservation). |

## Limitations (honest)

- **F1 lacks independent statistical review.** Packet committed; not yet
  commissioned (owner action).
- **Rust ≠ Lean mathematically.** Rust per-account type is `i64` (not
  unbounded `Int`); total is `i128`; missing-account/zero-operation, uniqueness,
  reachable-state, and failure semantics need one owner-approved contract.
- **No release scope, target estimand, or licensing decision** has been made.
- **F3 (ledger runtime refinement) is deferred.**

## Architecture

- `contracts/` — Lake project: `Contracts/Ledger.lean` (proofs), axiom-audit
  clean, no sorry
- `rust-contracts/` — executable ledger mirror (`cargo check --locked`)
- `fineprint/diabetes_conformal.py` — split-conformal core (MAPIE v1 API)
- `fineprint/ltt_diabetes.py` — LTT FPR control + synthetic FWER
- `fineprint/prospective.py` — prospective gate (dev/select/calibration/final
  ranks, locked final, bootstrap CIs, ECE baseline)
- `fineprint/repetitions.py` — F1 independent-draw study, cluster and
  simultaneous max-statistic upper bounds
- `fineprint/modsel.py` — selection-aware comparators: YK-baseline and
  ModSel-CP (Liang, Zhu & Barber 2026)
- `fineprint/openml_house.py` — the ONE OpenML set (house_16H, hashed)
- `selection/` — SHA256SUMS, HASHES.md, OPENML.md, PROSPECTIVE[-HOUSE16H].md,
  REPETITIONS.md, MODSEL-COMPARISON.md, F1-BOUND-AUDIT.md,
  EXTERNAL-REVIEW-PACKET.md
- `audit-logs/` — axiom-audit JSON; `docs/LEDGER-CONTRACT.md` — Lean/Rust
  refinement statement; `scripts/` — hash, report, axiom-manifest and
  F1-comparator runners
- `tests/` — research/data-integrity and release-gate checks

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
python scripts/f1_modsel_comparison.py --reps 2000 --workers 8  # comparator
python scripts/lean_axiom_audit.py               # regenerate the axiom manifest
```

**Pins:** Lean v4.34.0, elan, rustc 1.98.1, `mapie==1.5.0` (+ sklearn 1.9.1 /
numpy 2.5.3 / scipy 1.18.1 / joblib 1.6.0). `requirements.lock` freezes the
resolved transitive graph. Mathlib-free (CI-enforced).

LTT cite: Ann. Appl. Stat. 19(2), 2025, DOI 10.1214/24-AOAS1998.

**Spec:** V4 P1 final (research repo).
