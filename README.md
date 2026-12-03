# Fine Print

**Prove what your ledger preserves. Measure what your prediction intervals cover.**

Fine Print is a research repository with two independent tracks: machine-checked budget-ledger properties in Lean and held-out calibration experiments in Python. A Rust implementation lets you exercise ledger behavior at runtime. The proof, runtime tests, and statistical results answer different questions.

| If you want to… | Start here |
|---|---|
| See exactly what the ledger proves | [Lean ledger](contracts/Contracts/Ledger.lean) and [ledger contract](docs/LEDGER-CONTRACT.md) |
| Check overflow, failed transfers, and conservation in Rust | [Boundary tests](rust-contracts/tests/ledger_boundaries.rs) and [restricted-model tests](rust-contracts/tests/refinement_model.rs) |
| See how selection affects interval coverage and width | [Prospective protocol](selection/PROSPECTIVE.md) and [selection-aware comparison](selection/MODSEL-COMPARISON.md) |

## Quick start

Run each block from the repository root. The tracks can be used independently.

**Calibration — Python 3.12+.** Activate the virtual environment before installing the package. This example prints the final-split summary for diabetes without rewriting the saved report.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[test]"
python -c "from fineprint.prospective import run_prospective; print(run_prospective(dataset='diabetes')['final'])"
python -m pytest tests/ -q
```

On Windows PowerShell, use `.venv\Scripts\Activate.ps1` instead of `source`. The full test suite includes OpenML data checks; a cold cache can require network access. To regenerate reports, see the [calibration runner](scripts/run_prospective_calibration.py). It overwrites the corresponding tracked report.

**Ledger — Lean and Rust.** The Lean toolchain is [pinned](contracts/lean-toolchain); Rust CI uses 1.98.1.

```bash
(cd contracts && lake build)
cargo test --locked --manifest-path rust-contracts/Cargo.toml
```

Use a Bash-compatible shell for the subshell above. In PowerShell, run `lake build` from the `contracts` directory.

## What is proved, tested, or measured?

### Ledger

Lean proves conservation for the specified credit and debit operations, including the sender’s balance after debit. Rust tests cover runtime edge cases, including destination overflow and transfers that must fail without mutating balances. **There is no machine-checked Lean-to-Rust refinement theorem.** The [ledger contract](docs/LEDGER-CONTRACT.md) records where bounded integers and missing-account behavior differ from the Lean model.

### Calibration

The prospective protocol keeps development, selection, calibration, and final evaluation separate. It selects a candidate before using untouched labels for calibration, then measures coverage and width on a locked final split.

| Evidence | Recorded result |
|---|---|
| [Diabetes](selection/PROSPECTIVE.md) | **93.3%** final coverage; 95% row-bootstrap interval: 87.6–97.8%. Candidate ranking varied across splits. |
| [OpenML `house_16H`](selection/PROSPECTIVE-HOUSE16H.md) | **90.5%** final coverage; 95% row-bootstrap interval: 89.7–91.4%. |
| [Synthetic repetitions](selection/REPETITIONS.md) | At 10% nominal miscoverage, the approximate simultaneous 95% upper bound was **10.16%**, below the study’s 12% acceptance threshold. |
| [Locked-stack reproduction](selection/F1-ROBUSTNESS-RESULTS.md) | Run A reproduced the acceptance payload **byte for byte** on the pinned stack from a clean tree. |
| [Independent-seed replication](selection/F1-ROBUSTNESS-RESULTS.md) | Run B (seed base 20270101) gave a simultaneous bound of **10.11%**, below 12%, with no scenario mean shifted by more than 1.6 standard errors. |
| [ModSel-CP comparison](selection/MODSEL-COMPARISON.md) | Intervals were narrower in the paired synthetic comparison. This was diagnostic and did not change the acceptance rule. |

The coverage intervals describe fixed splits, not uncertainty from choosing a new split. The synthetic study does not prove coverage for arbitrary data. The two robustness runs were preregistered before generation and neither replaces the acceptance artifact. An [independent statistical review](selection/EXTERNAL-REVIEW-PACKET.md) was commissioned; the packet does not report a completed review. An [internal adversarial review](selection/F1-INTERNAL-ADVERSARIAL-REVIEW.md) answers the packet's eleven questions from the committed code, committed artifacts and upstream source, and records the one policy question, which the owner settled on 3 December 2026: the preregistered 0.12 gate stands and passed, and the release claim uses a derived 0.005 tolerance (0.105), the tightest value with three bootstrap standard errors of headroom over the widest cross-check; it is not an independent review and should not be cited as one.

## Verification and reproducibility

The [CI workflow](.github/workflows/ci.yml) runs Lean checking and axiom auditing, Python tests, and Rust formatting, linting, and compilation. **CI does not run Rust runtime tests**; run `cargo test --locked --manifest-path rust-contracts/Cargo.toml` locally for those. The ledger commands require Lean 4.34.0 via elan and Rust 1.98.1 with Cargo installed. See the [dependency lock](requirements.lock), [dataset fingerprints](selection/HASHES.md), [axiom audit](audit-logs/axiom-audit-2026-11-18.json), [synthetic bound audit](selection/F1-BOUND-AUDIT.md), and the [bound rerun and environment memo](selection/f1-bound-rerun-audit.md).

## License and citation

Code: [MIT](LICENSE). Cite Krishi Attri (2026), *Fine Print: Lean ledger contracts and split-conformal calibration gates*, [GitHub](https://github.com/Archerkattri/fine-print).
