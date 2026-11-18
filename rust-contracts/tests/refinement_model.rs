//! Differential checks of the public API against a reference model of the
//! restricted Lean semantics (F2 decisions of 18 November 2026).
//!
//! This is testing, not proof. The Lean side proves the restricted-state
//! invariants (`WellFormed` is closed under credit, debit and transfer); this
//! file checks that the Rust mirror implements the same operation table on
//! reachable states, including the error mapping and atomicity on failure.
//! The model is written from `docs/LEDGER-CONTRACT.md`, not from `Ledger`'s
//! implementation: it uses a `BTreeMap` and a separate control flow, so a
//! shared coding mistake would have to be made twice.

use std::collections::BTreeMap;

use rust_contracts::{Ledger, LedgerError};

/// Restricted Lean state: unique ids, non-negative balances, `i64` per
/// account, `i128` total. `BTreeMap` cannot represent duplicate ids.
#[derive(Clone, Default)]
struct Model {
    accounts: BTreeMap<u64, i64>,
}

impl Model {
    fn balance(&self, id: u64) -> i64 {
        self.accounts.get(&id).copied().unwrap_or(0)
    }

    fn total(&self) -> i128 {
        self.accounts.values().map(|b| i128::from(*b)).sum()
    }

    fn credit(&mut self, to: u64, n: u64) -> Result<(), LedgerError> {
        let n = i64::try_from(n).map_err(|_| LedgerError::Overflow)?;
        match self.accounts.get_mut(&to) {
            Some(balance) => {
                *balance = balance.checked_add(n).ok_or(LedgerError::Overflow)?;
            }
            None => {
                self.accounts.insert(to, n);
            }
        }
        Ok(())
    }

    fn debit(&mut self, from: u64, n: u64) -> Result<(), LedgerError> {
        let n = i64::try_from(n).map_err(|_| LedgerError::Overflow)?;
        match self.accounts.get_mut(&from) {
            Some(balance) if *balance >= n => {
                *balance -= n;
                Ok(())
            }
            // Absent source and insufficient funds are the same error, and a
            // zero debit from an absent account is still an error.
            _ => Err(LedgerError::InsufficientFunds),
        }
    }

    fn transfer(&mut self, from: u64, to: u64, n: u64) -> Result<(), LedgerError> {
        let n = i64::try_from(n).map_err(|_| LedgerError::Overflow)?;
        let source = *self
            .accounts
            .get(&from)
            .ok_or(LedgerError::InsufficientFunds)?;
        if source < n {
            return Err(LedgerError::InsufficientFunds);
        }
        if from == to {
            return Ok(());
        }
        let credited = match self.accounts.get(&to) {
            Some(balance) => Some(balance.checked_add(n).ok_or(LedgerError::Overflow)?),
            None => None,
        };
        // Preflight passed: apply both changes.
        *self.accounts.get_mut(&from).expect("source checked") -= n;
        match (self.accounts.get_mut(&to), credited) {
            (Some(balance), Some(value)) => *balance = value,
            (None, None) => {
                self.accounts.insert(to, n);
            }
            _ => unreachable!("destination presence and preflight must agree"),
        }
        Ok(())
    }
}

/// Deterministic xorshift64*, so the test has no dependency and is repeatable.
struct Rng(u64);

impl Rng {
    fn next(&mut self) -> u64 {
        let mut x = self.0;
        x ^= x >> 12;
        x ^= x << 25;
        x ^= x >> 27;
        self.0 = x;
        x.wrapping_mul(0x2545_F491_4F6C_DD1D)
    }

    fn below(&mut self, n: u64) -> u64 {
        self.next() % n
    }
}

#[test]
fn public_api_matches_the_restricted_model() {
    let mut rng = Rng(0x9E37_79B9_7F4A_7C15);
    let mut ledger = Ledger::new();
    let mut model = Model::default();
    let ids = 0u64..6;

    for step in 0..20_000 {
        let op = rng.below(3);
        let from = rng.below(6);
        let to = rng.below(6);
        // Amounts include the representability edges and zero, because the
        // absent-account rule differs from Lean's unrestricted `debit` only
        // at n = 0.
        let amount = match rng.below(8) {
            0 => 0,
            1 => 1,
            2 => i64::MAX as u64,
            3 => (i64::MAX as u64) + 1,
            4 => u64::MAX,
            _ => rng.below(50),
        };

        let (got, want) = match op {
            0 => (ledger.credit(from, amount), model.credit(from, amount)),
            1 => (ledger.debit(from, amount), model.debit(from, amount)),
            _ => (
                ledger.transfer(from, to, amount),
                model.transfer(from, to, amount),
            ),
        };
        assert_eq!(
            got, want,
            "step {step}: op {op} from {from} to {to} amount {amount}"
        );

        for id in ids.clone() {
            assert_eq!(
                ledger.balance(id),
                model.balance(id),
                "step {step}: balance {id}"
            );
            assert!(
                ledger.balance(id) >= 0,
                "step {step}: negative balance {id}"
            );
        }
        assert_eq!(ledger.total(), model.total(), "step {step}: total");
        assert!(ledger.total() >= 0, "step {step}: negative total");
    }
}

#[test]
fn zero_value_operations_on_an_absent_account_are_errors_in_both() {
    let mut ledger = Ledger::new();
    let mut model = Model::default();

    assert_eq!(ledger.debit(1, 0), model.debit(1, 0));
    assert_eq!(ledger.transfer(1, 2, 0), model.transfer(1, 2, 0));
    assert_eq!(ledger.debit(1, 0), Err(LedgerError::InsufficientFunds));
    assert_eq!(ledger.total(), 0);
}

#[test]
fn oversized_amounts_are_overflow_in_both() {
    let mut ledger = Ledger::new();
    let mut model = Model::default();
    ledger.credit(1, 10).unwrap();
    model.credit(1, 10).unwrap();

    for amount in [i64::MAX as u64 + 1, u64::MAX] {
        assert_eq!(ledger.credit(1, amount), model.credit(1, amount));
        assert_eq!(ledger.debit(1, amount), model.debit(1, amount));
        assert_eq!(ledger.transfer(1, 2, amount), model.transfer(1, 2, amount));
        assert_eq!(ledger.balance(1), model.balance(1));
        assert_eq!(ledger.total(), model.total());
    }
}
