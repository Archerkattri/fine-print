-- Budget-ledger domain contracts (fine-print P1 slice 2).
-- Mathlib-free: core tactics only. No sorry, no extra axioms.
--
-- Proof recipe (empirically derived): `omega` chokes on goals containing
-- unapplied-function atoms like `total t`, so all arithmetic closes via
-- pure helper lemmas (free vars only, omega-verified once) + rewriting.

namespace Budget

/-- Account id × balance (cents). -/
abbrev AcctId := Nat
abbrev Money := Int
abbrev Acct := AcctId × Money
abbrev Ledger := List Acct

/-- Pure arithmetic helpers (no ledger atoms; omega-safe). -/
theorem sub_add_cancel' (a b c : Int) : (a - b) + c = (a + c) - b := by omega
theorem add_sub_swap (a b c : Int) : a + (b - c) = (a + b) - c := by omega
theorem sub_add_idem (a b : Int) : a - b + b = a := by omega

/-- Total money in the ledger. -/
def total : Ledger → Money
  | [] => 0
  | (_, b) :: t => b + total t

/-- Balance of one account (sums duplicates). -/
def balance : Ledger → AcctId → Money
  | [], _ => 0
  | (i, b) :: t, j => if _ : i = j then b + balance t j else balance t j

/-- Credit `to` by `n` (first match; appends if absent). Always succeeds. -/
def credit : Ledger → AcctId → Nat → Ledger
  | [], to, n => [(to, n)]
  | (i, b) :: t, to, n =>
    if _ : i = to then (i, b + n) :: t else (i, b) :: credit t to n

/-- Credit adds exactly `n` to the total. -/
theorem total_credit (l : Ledger) (to : Nat) (n : Nat) :
    total (credit l to n) = total l + n := by
  induction l with
  | nil => simp [total, credit]
  | cons h t ih =>
    cases h with
    | mk i b =>
      simp only [credit]
      split
      · next heq => simp only [total]; ac_rfl
      · next heq => simp only [total]; rw [ih]; ac_rfl

/-- Balance through a non-matching cons. -/
theorem balance_cons_ne {i : Nat} {b : Int} {t : Ledger} {src : Nat}
    (h : ¬ i = src) : balance ((i, b) :: t) src = balance t src := by
  simp [balance, h]

/-- Debit `src` by `n`; requires a sufficiency proof, so no silent no-op. -/
def debit : (l : Ledger) → (src : AcctId) → (n : Nat) → (_ : balance l src ≥ n) → Ledger
  | [], _, _, _ => []
  | (i, b) :: t, src, n, h =>
    if heq : i = src then (i, b - n) :: t
    else
      (i, b) :: debit t src n (by
        have h2 := h
        rw [balance_cons_ne heq] at h2
        exact h2)

/-- Debit unfolding, matching branch. -/
theorem debit_cons_eq (i : Nat) (b : Int) (t : Ledger) (src : Nat) (n : Nat)
    (h : balance ((i, b) :: t) src ≥ n) (heq : i = src) :
    debit ((i, b) :: t) src n h = (i, b - n) :: t := by
  simp only [debit]
  split
  · next h' => rfl
  · next h' => exact absurd heq h'

/-- Debit unfolding, non-matching branch. -/
theorem debit_cons_ne (i : Nat) (b : Int) (t : Ledger) (src : Nat) (n : Nat)
    (h : balance ((i, b) :: t) src ≥ n) (ht : balance t src ≥ n)
    (hne : ¬ i = src) :
    debit ((i, b) :: t) src n h = (i, b) :: debit t src n ht := by
  simp only [debit]
  split
  · next h' => exact absurd h' hne
  · next h' => rfl

/-- Debit removes exactly `n` from the total. -/
theorem total_debit (l : Ledger) (src : Nat) (n : Nat) :
    ∀ (_ : balance l src ≥ n),
      total (debit l src n ‹balance l src ≥ n›) = total l - n := by
  induction l with
  | nil =>
    intro h
    -- Rewrite h FIRST (no dependents yet) so no inaccessible copy survives;
    -- then clear app-hyps: omega chokes on unapplied-function atoms.
    have e3 : balance ([] : Ledger) src = 0 := rfl
    rw [e3] at h
    have e1 : debit ([] : Ledger) src n h = [] := rfl
    have e2 : total ([] : Ledger) = 0 := rfl
    rw [e1, e2] at ⊢
    rename_i hghost
    clear e1 e2 e3 hghost
    unfold Money at h ⊢
    omega
  | cons h t ih =>
    cases h with
    | mk i b =>
      intro h
      by_cases heq : i = src
      · rw [debit_cons_eq i b t src n h heq]
        simp only [total]
        rw [sub_add_cancel']
      · have h2 := h
        rw [balance_cons_ne heq] at h2
        rw [debit_cons_ne i b t src n h h2 heq]
        simp only [total]
        rw [ih h2, add_sub_swap]

/-- Sender stays solvent: post-debit balance equals pre minus n (≥ 0). -/
theorem debit_sender_balance (l : Ledger) (src : Nat) (n : Nat) :
    ∀ (_ : balance l src ≥ n),
      balance (debit l src n ‹balance l src ≥ n›) src
        = balance l src - n := by
  induction l with
  | nil =>
    intro h
    have e1 : debit ([] : Ledger) src n h = [] := rfl
    rw [e1] at ⊢
    have e3 : balance ([] : Ledger) src = 0 := rfl
    rw [e3] at h ⊢
    rename_i hghost
    clear e1 e3 hghost
    unfold Money at h ⊢
    omega
  | cons h t ih =>
    cases h with
    | mk i b =>
      intro h
      by_cases heq : i = src
      · rw [debit_cons_eq i b t src n h heq]
        simp [balance, heq]
        rw [sub_add_cancel']
      · have h2 := h
        rw [balance_cons_ne heq] at h2
        rw [debit_cons_ne i b t src n h h2 heq]
        have e1 : balance ((i, b) :: debit t src n h2) src
            = balance (debit t src n h2) src := balance_cons_ne heq
        rw [e1, ih h2, balance_cons_ne heq]

/-- Transfer: debit then credit. Total is exactly preserved. -/
def transfer (l : Ledger) (src dst : Nat) (n : Nat)
    (h : balance l src ≥ n) : Ledger :=
  credit (debit l src n h) dst n

theorem total_transfer (l : Ledger) (src dst : Nat) (n : Nat)
    (h : balance l src ≥ n) :
    total (transfer l src dst n h) = total l := by
  have hd : total (debit l src n h) = total l - n := total_debit l src n h
  simp only [transfer]
  rw [total_credit, hd, sub_add_idem]

end Budget
