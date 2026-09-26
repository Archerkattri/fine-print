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
        Ledger { accounts: Vec::new() }
    }

    pub fn total(&self) -> Money {
        self.accounts.iter().map(|(_, b)| *b).sum()
    }

    pub fn balance(&self, id: AcctId) -> Money {
        self.accounts
            .iter()
            .filter(|(i, _)| *i == id)
            .map(|(_, b)| *b)
            .sum()
    }

    /// Credit `to` by `n`. Always succeeds (appends if absent).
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

    /// Transfer `n` from `from` to `to`. Total is exactly preserved.
    pub fn transfer(
        &mut self,
        from: AcctId,
        to: AcctId,
        n: u64,
    ) -> Result<(), LedgerError> {
        self.debit(from, n)?;
        self.credit(to, n)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Hand-rolled xorshift (no deps) for deterministic op fuzzing.
    struct Rng(u64);
    impl Rng {
        fn next(&mut self) -> u64 {
            let mut x = self.0;
            x ^= x << 13;
            x ^= x >> 7;
            x ^= x << 17;
            self.0 = x;
            x
        }
    }

    #[test]
    fn conservation_over_random_transfers() {
        let mut rng = Rng(0x1234_5678_9abc_def0);
        let mut l = Ledger::new();
        for acct in 0..8 {
            l.credit(acct, 1_000_000).unwrap();
        }
        let initial = l.total();
        for _ in 0..5_000 {
            let from = rng.next() % 8;
            let to = rng.next() % 8;
            let n = (rng.next() % 10_000) as u64;
            let _ = l.transfer(from, to, n);
            assert_eq!(l.total(), initial, "total must be conserved");
            for acct in 0..8 {
                assert!(l.balance(acct) >= 0, "no-negative-spend violated");
            }
        }
    }

    #[test]
    fn insufficient_funds_is_atomic() {
        let mut l = Ledger::new();
        l.credit(1, 50).unwrap();
        assert_eq!(l.debit(1, 51), Err(LedgerError::InsufficientFunds));
        assert_eq!(l.balance(1), 50);
        assert_eq!(l.total(), 50);
        assert_eq!(l.debit(999, 1), Err(LedgerError::InsufficientFunds));
    }

    #[test]
    fn transfer_preserves_total() {
        let mut l = Ledger::new();
        l.credit(1, 100).unwrap();
        l.transfer(1, 2, 30).unwrap();
        assert_eq!((l.balance(1), l.balance(2), l.total()), (70, 30, 100));
    }
}
