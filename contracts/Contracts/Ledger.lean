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

/-! ## Restricted state and refinement-facing invariants

The F2 owner decision (18 November 2026) restricts the refinement statement
to states Rust can actually construct: unique account ids and non-negative
balances, with amounts in `[0, i64::MAX]`. The lemmas below show that this
set is closed under the three operations and that Lean's duplicate-summing
`balance` collapses to the single-entry balance Rust exposes. They do not
prove a refinement relation; they make the restricted state meaningful. -/

/-- Unique account ids and non-negative balances. -/
def WellFormed (l : Ledger) : Prop :=
  (l.map Prod.fst).Nodup ∧ ∀ a ∈ l, 0 ≤ a.2

theorem wellFormed_nil : WellFormed [] := by
  refine ⟨by simp, ?_⟩
  intro a ha
  cases ha

theorem wellFormed_tail {i : Nat} {b : Int} {t : Ledger}
    (h : WellFormed ((i, b) :: t)) : WellFormed t := by
  obtain ⟨hnd, hnn⟩ := h
  refine ⟨(List.nodup_cons.mp hnd).2, ?_⟩
  intro a ha
  exact hnn a (List.mem_cons_of_mem (i, b) ha)

/-- Absent accounts have balance zero, so Rust's absent-account rule and
Lean's `balance` agree on the complement of the key set. -/
theorem balance_eq_zero_of_not_mem (l : Ledger) (src : Nat)
    (h : src ∉ l.map Prod.fst) : balance l src = 0 := by
  induction l with
  | nil => rfl
  | cons hd tl ih =>
    obtain ⟨i, b⟩ := hd
    by_cases heq : i = src
    · subst i
      exact absurd
        (List.mem_map_of_mem (f := Prod.fst) (List.mem_cons_self (a := (src, b)))) h
    · rw [balance_cons_ne heq]
      exact ih (fun hmem => h (List.mem_cons_of_mem i hmem))

/-- Under unique ids, the summed balance at `src` is the single entry's
balance, which is what Rust returns from `balance`. -/
theorem balance_eq_of_mem (l : Ledger) (src : Nat) (b : Int)
    (hnd : (l.map Prod.fst).Nodup) (hmem : (src, b) ∈ l) :
    balance l src = b := by
  induction l with
  | nil => cases hmem
  | cons hd tl ih =>
    obtain ⟨i, b'⟩ := hd
    have hnd' := List.nodup_cons.mp hnd
    by_cases heq : i = src
    · subst i
      rcases List.mem_cons.mp hmem with hhead | htail
      · have hb : b = b' := (Prod.mk.injEq ..).mp hhead |>.2
        cases hb
        simp [balance, balance_eq_zero_of_not_mem tl src hnd'.1]
      · exact absurd (List.mem_map_of_mem (f := Prod.fst) htail) hnd'.1
    · rw [balance_cons_ne heq]
      apply ih hnd'.2
      rcases List.mem_cons.mp hmem with hhead | htail
      · exact absurd ((Prod.mk.injEq ..).mp hhead).1.symm heq
      · exact htail

/-- Every account balance is non-negative on a restricted state. -/
theorem balance_nonneg (l : Ledger) (src : Nat) (h : WellFormed l) :
    0 ≤ balance l src := by
  induction l with
  | nil => simp [balance]
  | cons hd tl ih =>
    obtain ⟨i, b⟩ := hd
    have hb : 0 ≤ b := h.2 (i, b) (List.mem_cons_self ..)
    have hwf := wellFormed_tail h
    by_cases heq : i = src
    · subst i
      have hnd := List.nodup_cons.mp h.1
      have hz := balance_eq_zero_of_not_mem tl src hnd.1
      simp [balance, hz]
      exact hb
    · rw [balance_cons_ne heq]
      exact ih hwf

/-- The total of a restricted state is non-negative. -/
theorem total_nonneg (l : Ledger) (h : WellFormed l) : 0 ≤ total l := by
  induction l with
  | nil => simp [total]
  | cons hd tl ih =>
    obtain ⟨i, b⟩ := hd
    have hb : 0 ≤ b := h.2 (i, b) (List.mem_cons_self ..)
    have hrec := ih (wellFormed_tail h)
    change (0 : Int) ≤ b + total tl
    exact Int.add_nonneg (show 0 ≤ b from hb) hrec

/-- Keys added by a credit are either already present or exactly `to`. -/
theorem mem_keys_credit (l : Ledger) (to : Nat) (n : Nat) :
    ∀ a, a ∈ (credit l to n).map Prod.fst → a ∈ l.map Prod.fst ∨ a = to := by
  induction l with
  | nil =>
    intro a ha
    simp [credit] at ha
    exact Or.inr ha
  | cons hd tl ih =>
    obtain ⟨i, b⟩ := hd
    intro a ha
    by_cases heq : i = to
    · subst i
      simp [credit] at ha
      rcases ha with rfl | ha
      · exact Or.inl (List.mem_cons_self ..)
      · rcases ha with ⟨x, hx⟩
        exact Or.inl (List.mem_cons_of_mem to (List.mem_map.mpr ⟨(a, x), hx, rfl⟩))
    · have hcred : credit ((i, b) :: tl) to n = (i, b) :: credit tl to n := by
        simp [credit, heq]
      rw [hcred] at ha
      simp only [List.map_cons, List.mem_cons] at ha
      rcases ha with rfl | ha
      · exact Or.inl (List.mem_cons_self ..)
      · rcases ih a ha with h' | h'
        · exact Or.inl (List.mem_cons_of_mem i h')
        · exact Or.inr h'

theorem nodup_keys_credit (l : Ledger) (to : Nat) (n : Nat)
    (h : (l.map Prod.fst).Nodup) :
    ((credit l to n).map Prod.fst).Nodup := by
  induction l with
  | nil => simp [credit]
  | cons hd tl ih =>
    obtain ⟨i, b⟩ := hd
    have hnd := List.nodup_cons.mp h
    by_cases heq : i = to
    · subst i
      simpa [credit] using h
    · have ih' := ih hnd.2
      have hcred : credit ((i, b) :: tl) to n = (i, b) :: credit tl to n := by
        simp [credit, heq]
      rw [hcred, List.map_cons]
      refine List.nodup_cons.mpr ⟨?_, ih'⟩
      intro hmem
      rcases mem_keys_credit tl to n i hmem with h' | h'
      · exact hnd.1 h'
      · exact heq h'

theorem nonneg_credit (l : Ledger) (to : Nat) (n : Nat)
    (h : WellFormed l) : ∀ a ∈ credit l to n, 0 ≤ a.2 := by
  induction l with
  | nil =>
    intro a ha
    simp [credit] at ha
    subst ha
    exact Int.natCast_nonneg n
  | cons hd tl ih =>
    obtain ⟨i, b⟩ := hd
    have hb : 0 ≤ b := h.2 (i, b) (List.mem_cons_self ..)
    have hwf := wellFormed_tail h
    have hn : (0 : Int) ≤ (n : Int) := Int.natCast_nonneg n
    by_cases heq : i = to
    · subst i
      have hb' : 0 ≤ b := h.2 (to, b) (List.mem_cons_self ..)
      intro a ha
      simp [credit] at ha
      rcases ha with rfl | ha
      · exact Int.add_nonneg hb' hn
      · exact h.2 a (List.mem_cons_of_mem (to, b) ha)
    · intro a ha
      have hcred : credit ((i, b) :: tl) to n = (i, b) :: credit tl to n := by
        simp [credit, heq]
      rw [hcred] at ha
      rcases List.mem_cons.mp ha with rfl | ha
      · exact hb
      · exact ih hwf a ha

/-- Credit preserves the restricted state. -/
theorem wellFormed_credit (l : Ledger) (to : Nat) (n : Nat)
    (h : WellFormed l) : WellFormed (credit l to n) :=
  ⟨nodup_keys_credit l to n h.1, nonneg_credit l to n h⟩

/-- Debit does not change the key set, so uniqueness is preserved. -/
theorem keys_debit (l : Ledger) (src : Nat) (n : Nat) :
    ∀ (h : balance l src ≥ n),
      (debit l src n h).map Prod.fst = l.map Prod.fst := by
  induction l with
  | nil => intro h; rfl
  | cons hd tl ih =>
    obtain ⟨i, b⟩ := hd
    intro h
    by_cases heq : i = src
    · subst i
      rw [debit_cons_eq src b tl src n h rfl]
      rfl
    · have h2 : balance tl src ≥ n := by
        have := h
        rwa [balance_cons_ne heq] at this
      rw [debit_cons_ne i b tl src n h h2 heq]
      simp only [List.map_cons, ih h2]

/-- Debit preserves the restricted state: uniqueness is untouched, and the
sufficiency proof plus unique ids makes the debited entry non-negative. -/
theorem wellFormed_debit (l : Ledger) (src : Nat) (n : Nat) :
    ∀ (h : balance l src ≥ n), WellFormed l → WellFormed (debit l src n h) := by
  induction l with
  | nil =>
    intro h _
    exact wellFormed_nil
  | cons hd tl ih =>
    obtain ⟨i, b⟩ := hd
    intro h hwf
    have hnd := List.nodup_cons.mp hwf.1
    by_cases heq : i = src
    · subst i
      rw [debit_cons_eq src b tl src n h rfl]
      refine ⟨?_, ?_⟩
      · simpa using hwf.1
      · intro a ha
        rcases List.mem_cons.mp ha with rfl | ha
        · have hbal : balance ((src, b) :: tl) src = b :=
            balance_eq_of_mem ((src, b) :: tl) src b hwf.1 (List.mem_cons_self ..)
          have hn : (n : Int) ≤ b := by
            have := h
            rwa [hbal] at this
          exact Int.sub_nonneg_of_le hn
        · exact hwf.2 a (List.mem_cons_of_mem (src, b) ha)
    · have h2 : balance tl src ≥ n := by
        have := h
        rwa [balance_cons_ne heq] at this
      rw [debit_cons_ne i b tl src n h h2 heq]
      have ihw := ih h2 (wellFormed_tail hwf)
      refine ⟨?_, ?_⟩
      · rw [List.map_cons, keys_debit tl src n h2]
        exact List.nodup_cons.mpr hnd
      · intro a ha
        rcases List.mem_cons.mp ha with rfl | ha
        · exact hwf.2 (i, b) (List.mem_cons_self ..)
        · exact ihw.2 a ha

/-- Transfer preserves the restricted state. -/
theorem wellFormed_transfer (l : Ledger) (src dst : Nat) (n : Nat)
    (h : balance l src ≥ n) (hwf : WellFormed l) :
    WellFormed (transfer l src dst n h) :=
  wellFormed_credit (debit l src n h) dst n (wellFormed_debit l src n h hwf)

end Budget
