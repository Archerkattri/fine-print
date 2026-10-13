//! Budget-ledger contracts, Rust mirror of `Contracts/Ledger.lean`.
//! Total conservation + no-negative-spend, enforced by types + tests
//! (proofs live in Lean; this crate is the executable contract set).

pub type AcctId = u64;
pub type Money = i64;

#[derive(Debug, Clone, Default)]
pub struct Ledger {
    accounts: Vec<(AcctId, Money)>,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum LedgerError {
    InsufficientFunds,
    Overflow,
}

impl Ledger {
    pub fn new() -> Self {
        Ledger {
            accounts: Vec::new(),
        }
    }

    /// Sum account balances in a wider type than the per-account `Money`.
    pub fn total(&self) -> i128 {
        self.accounts
            .iter()
            .map(|(_, balance)| i128::from(*balance))
            .sum()
    }

    pub fn balance(&self, id: AcctId) -> Money {
        self.accounts
            .iter()
            .filter(|(i, _)| *i == id)
            .map(|(_, b)| *b)
            .sum()
    }

    /// Credit `to` by `n`, returning `Overflow` if the balance cannot represent it.
    pub fn credit(&mut self, to: AcctId, n: u64) -> Result<(), LedgerError> {
        let n = Money::try_from(n).map_err(|_| LedgerError::Overflow)?;
        match self.accounts.iter_mut().find(|(i, _)| *i == to) {
            Some((_, b)) => {
                *b = b.checked_add(n).ok_or(LedgerError::Overflow)?;
            }
            None => self.accounts.push((to, n)),
        }
        Ok(())
    }

    /// Debit `from` by `n`. Fails atomically on insufficient funds.
    pub fn debit(&mut self, from: AcctId, n: u64) -> Result<(), LedgerError> {
        let n = Money::try_from(n).map_err(|_| LedgerError::Overflow)?;
        let idx = self.accounts.iter().position(|(i, _)| *i == from);
        match idx {
            Some(k) if self.accounts[k].1 >= n => {
                self.accounts[k].1 -= n;
                Ok(())
            }
            _ => Err(LedgerError::InsufficientFunds),
        }
    }

    /// Transfer `n` from `from` to `to`. Fails without changing either balance.
    pub fn transfer(&mut self, from: AcctId, to: AcctId, n: u64) -> Result<(), LedgerError> {
        let amount = Money::try_from(n).map_err(|_| LedgerError::Overflow)?;
        let source_idx = self
            .accounts
            .iter()
            .position(|(id, _)| *id == from)
            .ok_or(LedgerError::InsufficientFunds)?;
        if self.accounts[source_idx].1 < amount {
            return Err(LedgerError::InsufficientFunds);
        }

        if from == to {
            return Ok(());
        }

        let destination_idx = self.accounts.iter().position(|(id, _)| *id == to);
        let credited_balance = match destination_idx {
            Some(idx) => Some(
                self.accounts[idx]
                    .1
                    .checked_add(amount)
                    .ok_or(LedgerError::Overflow)?,
            ),
            None => None,
        };

        self.accounts[source_idx].1 -= amount;
        match (destination_idx, credited_balance) {
            (Some(idx), Some(balance)) => self.accounts[idx].1 = balance,
            (None, None) => self.accounts.push((to, amount)),
            _ => unreachable!("destination index and checked balance must agree"),
        }
        Ok(())
    }
}
