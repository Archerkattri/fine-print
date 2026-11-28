# fine-print — Lean Contracts + Calibration

> **Two halves with one discipline: prove it or measure it.**
> Budget-ledger contracts (Lean 4, mathlib-free, CI-enforced) with machine-checked
> conservation proofs and a Rust executable mirror; plus split-conformal calibration
> gates (MAPIE) with prospective dev/select/calibration/final evaluation.

[![CI](https://img.shields.io/github/actions/workflow/status/Archerkattri/fine-print/ci.yml?branch=main&label=CI)](https://github.com/Archerkattri/fine-print/actions)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Lean 4.34.0](https://img.shields.io/badge/Lean-4.34.0-blue)](https://lean-lang.org/)
[![Rust 1.98.1](https://img.shields.io/badge/Rust-1.98.1-orange)](https://www.rust-lang.org/)

---

## Who this is for

Researchers and engineers who need to verify that a budget ledger conserves
value under all operations, and that calibration intervals actually cover at
their nominal level — with machine-checked proofs where possible and
measured evidence where not. If you are building a conformal prediction
pipeline and need to know whether your selection protocol keeps its coverage
guarantee, this repo measures that directly.

## What it does

1. **Budget-ledger contracts** — total / balance / credit / debit with
   machine-checked conservation (`total_credit`, `total_debit`,
   `debit_sender_balance`). Debit takes a sufficiency proof, so overspend is
   unrepresentable (no silent no-op). A Rust crate mirrors the ledger as
   executable contracts: preflights transfers so overflow cannot leave a partial
   debit, accumulates totals in `i128` rather than overflowing the per-account
   `i64` balance type, and has 13 boundary tests.
2. **Calibration selection** — split-conformal intervals, LTT risk control,
   FWER checks, and a prospective dev/select/calibration/final protocol that
   picks a conformal variant on select data, calibrates on untouched labels, and
   evaluates it ONCE on locked final data. MAPIE v1 API, zero method novelty.

## What it does NOT claim

- **No CP/LTT/FWER method novelty.** MAPIE is applied as a library.
- **No benchmark claims** off probcal numbers.
- **Calibration ranks at diabetes-N are unstable** (measured, reported as a
  finding).
- **F1 repetition study checks marginal miscoverage on synthetic data** — not
  a proof of the finite-sample 0.10 guarantee for arbitrary data.
- **F3 (ledger refinement) is not machine-checked** — the Lean/Rust refinement
  is a statement, not a theorem.

## Key results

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

- **F1 lacks independent statistical review.** Packet committed and marked
  "commissioned"; review not yet received. (Owner action.)
- **Rust ≠ Lean mathematically.** Rust per-account type is `i64` (not
  unbounded `Int`); total is `i128`; missing-account/zero-operation, uniqueness,
  reachable-state, and failure semantics need one owner-approved contract.
- **No release scope, target estimand, or licensing decision** has been made
  (decisions recorded in plans doc, 28 Nov 2026).
- **F3 (ledger runtime refinement) is deferred.** The refinement statement is
  recorded with all divergences; no machine-checked link.

## Architecture

| Component | Purpose |
|---|---|
| `contracts/` | Lake project: `Contracts/Ledger.lean` (proofs), axiom-audit clean, no sorry |
| `rust-contracts/` | Executable ledger mirror (`cargo check --locked`) |
| `fineprint/diabetes_conformal.py` | Split-conformal core (MAPIE v1 API) |
| `fineprint/ltt_diabetes.py` | LTT FPR control + synthetic FWER |
| `fineprint/prospective.py` | Prospective gate (dev/select/calibration/final ranks, locked final, bootstrap CIs, ECE baseline) |
| `fineprint/repetitions.py` | F1 independent-draw study, cluster and simultaneous max-statistic upper bounds |
| `fineprint/modsel.py` | Selection-aware comparators: YK-baseline and ModSel-CP (Liang, Zhu & Barber 2026) |
| `fineprint/openml_house.py` | The ONE OpenML set (house_16H, hashed) |
| `selection/` | SHA256SUMS, HASHES.md, OPENML.md, PROSPECTIVE[-HOUSE16H].md, REPETITIONS.md, MODSEL-COMPARISON.md, F1-BOUND-AUDIT.md, EXTERNAL-REVIEW-PACKET.md |
| `audit-logs/` | Axiom-audit JSON; `docs/LEDGER-CONTRACT.md` — Lean/Rust refinement statement |
| `scripts/` | Hash, report, axiom-manifest and F1-comparator runners |
| `tests/` | Research/data-integrity and release-gate checks |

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

**LTT cite:** Ann. Appl. Stat. 19(2), 2025, DOI 10.1214/24-AOAS1998.

## License

MIT — see [LICENSE](LICENSE).

## Citation

If you use this work, please cite:

> Attri, K. (2026). *fine-print: Lean ledger contracts + split-conformal
> calibration gates.* GitHub: https://github.com/Archerkattri/fine-print

## Contact

Maintainer: Krishi Attri — krishiattriwork@gmail.com
GitHub: [@Archerkattri](https://github.com/Archerkattri)

## Acknowledgements

- MAPIE v1 API for split-conformal intervals.
- Liang, Zhu & Barber (2026) for the ModSel-CP construction.
- Lean 4 and elan for the proof toolchain.
- Rust toolchain for the executable ledger mirror.
