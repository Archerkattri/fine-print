# Ledger contract: Lean specification vs Rust executable mirror

Status: **proposed contract with adopted semantics; no refinement proof.**
On 18 November 2026 the owner accepted option A in every row of the decision
table: Rust keeps `i64` balances and an `i128` total, absent-account zero
operations stay errors, duplicate ids and negative balances are illegal, the
aggregate-total claim is the reachable-state argument, and the two error
variants stay distinct. The refinement statement below is written against
those decisions. The Lean side proves the restricted-state invariants; the
Rust side is tested against an independent model, not proved to refine Lean.

## Representations

| | Lean (`contracts/Contracts/Ledger.lean`) | Rust (`rust-contracts/src/lib.rs`) |
|---|---|---|
| Ledger | `List (Nat × Int)` | `Vec<(u64, i64)>` |
| Account id | `Nat` (unbounded) | `u64` |
| Balance | `Int` (unbounded, may be negative) | `i64` (non-negative by construction) |
| Total | `Int` | `i128` |
| Failure | unrepresentable: `debit`/`transfer` take a `balance ≥ n` proof (the correspondence also assumes `Present` for the source) | `Result<(), LedgerError>` |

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

`total_credit`, `total_debit`, `debit_sender_balance`, `total_transfer`; the
restricted-state lemmas `wellFormed_nil`, `wellFormed_tail`,
`balance_eq_zero_of_not_mem`, `balance_eq_of_mem`, `balance_nonneg`,
`total_nonneg`, `mem_keys_credit`, `nodup_keys_credit`, `nonneg_credit`,
`wellFormed_credit`, `keys_debit`, `wellFormed_debit`, `wellFormed_transfer`;
the arithmetic helpers `sub_add_cancel'`, `add_sub_swap`, `sub_add_idem`; and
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
3. **Zero-value operations (resolved).** In Lean, `balance [] src = 0 ≥ 0`, so
   `debit [] src 0 _` returns `[]` and a zero transfer from an absent account
   succeeds, creating the destination with balance `0`. In Rust, `debit` and
   `transfer` return `InsufficientFunds` for an absent source even when
   `n = 0`. The adopted contract keeps the Rust behaviour and strengthens the
   Lean precondition used for the correspondence to `Present l src`; the
   integration test `zero_value_transfer_from_absent_source_is_insufficient_funds`
   pins the Rust side.
4. **Failure behavior.** Lean has no error value: preconditions are proofs.
   Rust returns `LedgerError`. The contract must state that every Rust error
   corresponds to a Lean precondition violation or a representability
   failure, and that no Rust error mutates state.
5. **Aggregate range (resolved as an argument).** `i128` totals cannot overflow
   for any ledger constructible through the public API (each entry is `i64`
   and the vector cannot exceed addressable memory). The adopted contract
   states this as an argument, not a proved bound, and adds no error path.

## Audit trail

The 2026-11-18 artifact (`audit-logs/axiom-audit-2026-11-18.json`) covers all
twenty public declarations, including the restricted-state lemmas, and reports
only `propext` and `Quot.sound`; it is reproducible with
`scripts/lean_axiom_audit.py`. It supersedes the 2026-11-06 artifact (seven
declarations) and the 2026-09-26 artifact (six declarations, missing
`total_transfer`).

## Decisions adopted — 18 November 2026

The owner accepted option A in every row. The contract is:

1. **Numeric domain.** Rust keeps `i64` balances and an `i128` total. The
   refinement statement covers balances in `[0, i64::MAX]` and totals in
   `i128`; amounts are `u64` and are rejected with `Overflow` above
   `i64::MAX`.
2. **Missing account at `n = 0`.** Rust's `InsufficientFunds` for an absent
   source stands. The Lean side of the correspondence uses the strengthened
   precondition `Present l src` (below), so the zero-value divergence sits
   inside the statement rather than being an exception to it.
3. **Duplicate ids and negative balances.** Both are illegal. The
   correspondence is restricted to `WellFormed` states: unique keys and
   non-negative balances. Rust cannot construct anything else through the
   public API.
4. **Aggregate total.** The contract states the reachable-state argument:
   each entry is an `i64`, the vector cannot exceed addressable memory, and
   the `i128` sum therefore cannot overflow for any constructible ledger.
   This is an argument, not a proved bound, and no error path is added.
5. **Error taxonomy.** `InsufficientFunds` covers Lean precondition failures;
   `Overflow` covers amounts or balances outside the representable range.
   Every error leaves the ledger unchanged.

## The refinement statement

Let `WellFormed l` mean that `l` has unique keys and every balance is
non-negative, and let `Present l src` mean `∃ b, (src, b) ∈ l`. For every
reachable Rust ledger `r` (unique ids, `0 ≤ b ≤ i64::MAX`), every `src`,
`dst` and `n : u64`:

1. If `n > i64::MAX`, `credit`, `debit` and `transfer` return `Overflow` and
   leave `r` unchanged. The Lean statement quantifies over `n : Nat` with
   `n ≤ i64::MAX`; the rejected amounts are unrepresentable, not
   precondition violations.
2. Otherwise let `l` be the Lean ledger corresponding to `r`. If
   `src ∉ keys l` (debit/transfer), Rust returns `InsufficientFunds` and
   leaves `r` unchanged. The Lean correspondence uses `Present l src`, which
   the unrestricted `debit` does not require when `n = 0`.
3. Otherwise, if `balance l src < n`, Rust returns `InsufficientFunds` and
   leaves `r` unchanged; this is exactly the violation of Lean's
   `balance l src ≥ n` precondition.
4. Otherwise Rust returns `Ok`, the resulting ledger corresponds to
   `debit l src n _`, `credit l dst n` or `transfer l src dst n _`, and:
   - the key set is unchanged by debit and transfer; credit adds `dst` only
     when absent;
   - every balance stays in `[0, i64::MAX]`;
   - `credit` increases the total by `n`, `debit` decreases it by `n`, and
     `transfer` preserves it.

Equivalently: on `WellFormed` states, the Rust result is either the Lean
result on the corresponding restricted state, or the error that the
corresponding Lean precondition excludes, and no error mutates state.

This is a statement, not a theorem. There is no machine-checked link between
the Lean development and the Rust code.

## What backs the statement

- **Proved (Lean).** `WellFormed` is closed under `credit`, `debit` and
  `transfer` (`wellFormed_credit`, `wellFormed_debit`,
  `wellFormed_transfer`); `balance` at a present key equals the entry's
  balance and is zero off the key set (`balance_eq_of_mem`,
  `balance_eq_zero_of_not_mem`); balances and totals are non-negative
  (`balance_nonneg`, `total_nonneg`). The conservation theorems
  (`total_credit`, `total_debit`, `total_transfer`, `debit_sender_balance`)
  are unchanged.
- **Tested (Rust).** `rust-contracts/tests/refinement_model.rs` compares the
  public API with an independent `BTreeMap` model of the restricted semantics
  over 20,000 deterministic random operations, including zero amounts,
  `i64::MAX`, `i64::MAX + 1` and `u64::MAX`, and checks result equality,
  per-account balances, non-negativity and total conservation after every
  step. The 13 boundary tests still pin the named failure cases.
- **Not established.** No refinement proof; the Rust model test is
  differential testing, not verification; the `i128` total argument is not a
  proved bound; the Lean specification is not shown to capture every intended
  software invariant.

## Options considered (owner chose A in every row)

Retained for the record. The recommendation column is the smallest change
that lets a refinement statement be written without weakening either side's
tested behaviour.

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
