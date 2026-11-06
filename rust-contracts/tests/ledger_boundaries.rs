//! Boundary and failure-atomicity checks for the executable ledger mirror.
//!
//! These live outside `src/` deliberately: the crate's inline unit-test
//! module was removed by owner request, but F2 still requires boundary
//! coverage of the public API. Nothing here changes the public surface.

// Crate name is the package name with dashes → underscores; keep in sync
// with `Cargo.toml` if the package is ever renamed.
use rust_contracts::{Ledger, LedgerError};

fn funded(entries: &[(u64, i64)]) -> Ledger {
    let mut ledger = Ledger::new();
    for &(id, balance) in entries {
        if balance > 0 {
            ledger.credit(id, balance as u64).unwrap();
        }
    }
    ledger
}

#[test]
fn credit_overflow_leaves_balance_unchanged() {
    let mut ledger = funded(&[(1, i64::MAX)]);
    assert_eq!(ledger.credit(1, 1), Err(LedgerError::Overflow));
    assert_eq!(ledger.balance(1), i64::MAX);
    assert_eq!(ledger.total(), i128::from(i64::MAX));
}

#[test]
fn credit_rejects_amounts_wider_than_money() {
    let mut ledger = Ledger::new();
    assert_eq!(ledger.credit(1, u64::MAX), Err(LedgerError::Overflow));
    assert_eq!(ledger.balance(1), 0);
    assert_eq!(ledger.total(), 0);
}

#[test]
fn debit_of_absent_account_is_an_error_not_a_noop() {
    let mut ledger = Ledger::new();
    assert_eq!(ledger.debit(9, 0), Err(LedgerError::InsufficientFunds));
    assert_eq!(ledger.total(), 0);
}

#[test]
fn failed_debit_does_not_change_state() {
    let mut ledger = funded(&[(1, 5)]);
    assert_eq!(ledger.debit(1, 6), Err(LedgerError::InsufficientFunds));
    assert_eq!(ledger.balance(1), 5);
    assert_eq!(ledger.total(), 5);
}

#[test]
fn transfer_destination_overflow_is_atomic() {
    // The pre-fix implementation debited first and then failed to credit,
    // destroying money. Destination preflight must fail before any mutation.
    let mut ledger = funded(&[(1, 1), (2, i64::MAX)]);
    assert_eq!(ledger.transfer(1, 2, 1), Err(LedgerError::Overflow));
    assert_eq!(ledger.balance(1), 1);
    assert_eq!(ledger.balance(2), i64::MAX);
    assert_eq!(ledger.total(), i128::from(i64::MAX) + 1);
}

#[test]
fn transfer_rejects_oversized_amount_before_mutation() {
    let mut ledger = funded(&[(1, 10), (2, 0)]);
    assert_eq!(ledger.transfer(1, 2, u64::MAX), Err(LedgerError::Overflow));
    assert_eq!(ledger.balance(1), 10);
    assert_eq!(ledger.balance(2), 0);
}

#[test]
fn transfer_failure_keeps_total_conserved() {
    let mut ledger = funded(&[(1, 3), (2, i64::MAX)]);
    let before = ledger.total();
    assert!(ledger.transfer(1, 2, 3).is_err());
    assert_eq!(ledger.total(), before);
}

#[test]
fn self_transfer_is_a_noop_after_the_funds_check() {
    let mut ledger = funded(&[(1, 7)]);
    assert_eq!(ledger.transfer(1, 1, 3), Ok(()));
    assert_eq!(ledger.balance(1), 7);
    assert_eq!(ledger.total(), 7);

    // Lean's `transfer` still requires a sufficiency proof, so Rust keeps
    // the same precondition rather than silently no-oping.
    assert_eq!(
        ledger.transfer(1, 1, 8),
        Err(LedgerError::InsufficientFunds)
    );
    assert_eq!(ledger.balance(1), 7);
}

#[test]
fn transfer_to_a_new_account_creates_it() {
    let mut ledger = funded(&[(1, 4)]);
    assert_eq!(ledger.transfer(1, 2, 4), Ok(()));
    assert_eq!(ledger.balance(1), 0);
    assert_eq!(ledger.balance(2), 4);
    assert_eq!(ledger.total(), 4);
}

#[test]
fn transfer_of_absent_source_is_an_error() {
    let mut ledger = funded(&[(2, 1)]);
    assert_eq!(
        ledger.transfer(1, 2, 0),
        Err(LedgerError::InsufficientFunds)
    );
    assert_eq!(ledger.total(), 1);
}

#[test]
fn zero_value_transfer_from_a_funded_account_is_a_noop() {
    let mut ledger = funded(&[(1, 5)]);
    assert_eq!(ledger.transfer(1, 2, 0), Ok(()));
    assert_eq!(ledger.balance(1), 5);
    assert_eq!(ledger.balance(2), 0);
    assert_eq!(ledger.total(), 5);
}

// Divergence note (F2 owner decision): Rust rejects a zero-value transfer
// from an absent source with `InsufficientFunds`, while Lean's
// `debit [] src 0 _` returns `[]` because `balance [] src = 0 ≥ 0`. The test
// below pins the current Rust behavior; aligning the two requires the
// missing-account/zero-operation contract the plan leaves to the owner.
#[test]
fn zero_value_transfer_from_absent_source_is_insufficient_funds() {
    let mut ledger = Ledger::new();
    assert_eq!(
        ledger.transfer(1, 2, 0),
        Err(LedgerError::InsufficientFunds)
    );
    assert_eq!(ledger.total(), 0);
}

#[test]
fn repeated_transfers_preserve_conservation() {
    let mut ledger = funded(&[(1, 100), (2, 0)]);
    for amount in [1_u64, 2, 3, 5, 8, 13] {
        ledger.transfer(1, 2, amount).unwrap();
        assert_eq!(ledger.total(), 100);
    }
    assert_eq!(ledger.balance(1), 68);
    assert_eq!(ledger.balance(2), 32);
}
