# Ledger contract: Lean specification vs Rust executable mirror

Status: **proposed contract, not an approved refinement proof.** Items marked
DECIDE need the owner's numeric-domain and failure-semantics decision (plan
F2). This document records what each side actually does today, so the gap is
explicit instead of implied by matching theorem names.

## Representations

| | Lean (`contracts/Contracts/Ledger.lean`) | Rust (`rust-contracts/src/lib.rs`) |
|---|---|---|
| Ledger | `List (Nat × Int)` | `Vec<(u64, i64)>` |
| Account id | `Nat` (unbounded) | `u64` |
| Balance | `Int` (unbounded, may be negative) | `i64` (non-negative by construction) |
| Total | `Int` | `i128` |
| Failure | unrepresentable: `debit`/`transfer` take a `balance ≥ n` proof | `Result<(), LedgerError>` |

## Operations as implemented

- **Credit** — Lean replaces the first matching entry and appends when absent;
  Rust does the same. Lean is total; Rust returns `Overflow` for
  `n > i64::MAX` or for `checked_add` failure, and leaves the balance
  unchanged on error.
- **Debit** — Lean recurses with a sufficiency proof, so overspend cannot be
  written. Rust returns `InsufficientFunds` for absent accounts and for
  `balance < n`; state is unchanged. Both treat the amount as unsigned
  (Lean `Nat`, Rust `u64` narrowed to `i64`).
- **Transfer** — Lean is `credit (debit l src n h) dst n` and therefore
  requires the same proof. Rust preflights the source balance *and* the
  destination `checked_add` before mutating either entry, then applies both
  changes. A failed transfer leaves the complete state unchanged, including
  the destination overflow case that previously debited first.
- **Self-transfer** — Lean's `transfer` still requires `balance src ≥ n` and
  then cancels. Rust checks the source balance first and returns `Ok(())`
  without mutation; insufficient funds still errors.
- **Total** — Lean sums `Int`; Rust widens each `i64` into `i128` before
  summing.

## Proven Lean theorems

`total_credit`, `total_debit`, `debit_sender_balance`, `total_transfer`, plus
the arithmetic helpers `sub_add_cancel'`, `add_sub_swap`, `sub_add_idem` and
the unfolding lemmas `balance_cons_ne`, `debit_cons_eq`, `debit_cons_ne`.
No `sorry`; the intended axiom set is `propext` and `Quot.sound`.

## Known divergences

1. **Numeric domain.** Lean balances and totals are unbounded `Int`; Rust
   balances are `i64` and totals `i128`. Rust amounts are `u64`, narrowed to
   `i64`. There is no refinement proof between the types — only matching
   operation names.
2. **Reachable states.** Lean accepts arbitrary lists, including duplicate
   account ids and negative balances. Rust's public API cannot create a
   duplicate id (append only when absent) and cannot create a negative
   balance. Any refinement statement must therefore restrict the Lean state
   set, not the Rust one.
3. **Zero-value operations (DECIDE).** In Lean, `balance [] src = 0 ≥ 0`, so
   `debit [] src 0 _` returns `[]` and a zero transfer from an absent account
   succeeds, creating the destination with balance `0`. In Rust, `debit` and
   `transfer` return `InsufficientFunds` for an absent source even when
   `n = 0`. The integration test
   `zero_value_transfer_from_absent_source_is_insufficient_funds` pins the
   current Rust behavior; alignment needs the owner's missing-account rule.
4. **Failure behavior.** Lean has no error value: preconditions are proofs.
   Rust returns `LedgerError`. The contract must state that every Rust error
   corresponds to a Lean precondition violation or a representability
   failure, and that no Rust error mutates state.
5. **Aggregate range.** `i128` totals cannot overflow for any ledger
   constructible through the public API (each entry is `i64` and the vector
   cannot exceed addressable memory), but this is an argument, not a proved
   bound. DECIDE whether a bounded total is part of the contract.

## What is proved vs tested

- **Proved (Lean):** the four conservation/solvency statements above, for
  arbitrary `List (Nat × Int)` states satisfying the stated proofs. The
  regenerated audit (`audit-logs/axiom-audit-2026-11-06.json`) covers seven
  declarations — including `total_transfer` — and reports only `propext` and
  `Quot.sound`; it is reproducible with `scripts/lean_axiom_audit.py`.
- **Tested (Rust):** thirteen boundary tests in
  `rust-contracts/tests/ledger_boundaries.rs` cover credit/debit/transfer
  overflow, destination-overflow atomicity, oversized `u64` amounts, absent
  accounts, self-transfer, zero transfers, repeated transfers, and total
  conservation. They are executable checks, not a proof.
- **Not established:** that the Rust implementation refines the Lean
  specification, or that the Lean specification captures every intended
  software invariant.

Status of the audit trail: the 2026-09-26 artifact is superseded. It listed
six declarations and omitted `total_transfer`, so it could not support a
claim about the current public theorem set; cite the 2026-11-06 artifact
instead.

## Decisions required before calling Rust an executable mirror

- DECIDE: bounded refinement (restrict Lean states to unique ids, bounded
  non-negative balances) or aligned semantics (change one side).
- DECIDE: missing-account and zero-value behavior.
- DECIDE: whether duplicate ids and negative balances are legal states.
- DECIDE: permitted amount range and aggregate total range.
- DECIDE: error taxonomy (`InsufficientFunds` vs `Overflow`) and whether an
  absent account differs from a zero-balance account.

## Options for the owner (recommendations, not decisions)

Nothing in this table is adopted; it only makes each open choice concrete.
The recommendation column is the smallest change that would let a refinement
statement be written without weakening either side's tested behaviour.

| Question | Option A | Option B | Recommendation |
|---|---|---|---|
| Numeric domain | Keep Rust `i64` balances and `i128` total; state the refinement relation for balances in `[0, i64::MAX]` and sums in `i128` | Make Rust arbitrary-precision and keep Lean `Int` unchanged | A: matches intended use and keeps the tested API; B adds a dependency without proving anything new |
| Missing account at `n = 0` | Keep Rust's `InsufficientFunds` for an absent source and add the same precondition to the Lean statement used for refinement | Adopt Lean's behaviour in Rust: a zero debit or transfer creates/uses the account | A: an absent account is a caller error, and create-on-zero is a poor default for value movement |
| Duplicate ids / negative balances | Declare them illegal and restrict the refinement statement to `Nodup` keys with non-negative balances | Allow them in Rust to match the unrestricted Lean state space | A: Rust cannot construct either state today |
| Aggregate total | Contract only the reachable-state argument: `i128` cannot overflow for any constructible ledger, and say that this is an argument, not a proved bound | Add a checked total with an explicit error and a proved range | A: for reachable states the error is unreachable, so an error path would be untestable and misleading |
| Error taxonomy | Keep `InsufficientFunds` for precondition failures and `Overflow` for representability, and require every error to map to a Lean precondition violation or an unrepresentable amount | Collapse both into one error variant | A: the distinction is already covered by the boundary tests |

Choosing the A column in every row yields a refinement statement of the form
"for every reachable Rust ledger and amount, the Rust result equals the Lean
result on the corresponding restricted state, or returns the error that the
corresponding Lean precondition excludes", plus atomicity on error. That is
still a proposal; no refinement proof exists yet.
