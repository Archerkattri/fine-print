# P1 — Lean contracts + calibration

Spec: `laptop-projects-research/REFINEMENT-PERSONAL-V4-2026-09-17.md` (P1 final).
Pins: Lean v4.34.0, elan v4.2.4, rustc 1.98.1, mapie==1.5.0 (+ sklearn 1.9.1 /
numpy 2.5.3 / scipy 1.18.1 / joblib 1.6.0). Mathlib-free (CI-enforced).
Calib env (Linux FS): `/home/krishi/.feasibility/venvs/p1proj`.
Rust builds: set CARGO_TARGET_DIR to Linux FS (DrvFs target/ is slow).
LTT cite: Ann. Appl. Stat. 19(2), 2025, DOI 10.1214/24-AOAS1998.
