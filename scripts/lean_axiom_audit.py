"""Regenerate the Lean axiom-audit artifact from the actual source.

The checked-in artifact from 2026-09-26 lists six declarations and omits
`total_transfer`, so it cannot support a claim about the current public
theorem set. This script asks Lean for the axioms of every theorem in
`Contracts/Ledger.lean` and writes a dated JSON manifest.

Requires Lean v4.34.0 (see contracts/lean-toolchain) and a working `lake`.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTRACTS = ROOT / "contracts"
LEDGER = CONTRACTS / "Contracts" / "Ledger.lean"
ALLOWED = ("propext", "Quot.sound")
AXIOM_RE = re.compile(r"^'([^']+)' depends on axioms: \[(.*)\]$")

# The public contract set. Helper lemmas (sub_add_cancel' and friends) are
# deliberately excluded: they are arithmetic support, and their names contain
# apostrophes that make textual axiom output ambiguous.
AUDIT_DECLARATIONS = (
    "total_credit",
    "total_debit",
    "debit_sender_balance",
    "total_transfer",
    "balance_cons_ne",
    "debit_cons_eq",
    "debit_cons_ne",
    # Restricted-state lemmas added with the F2 refinement statement
    # (18 November 2026). They are part of the claim, so they are audited.
    "wellFormed_nil",
    "wellFormed_tail",
    "balance_eq_zero_of_not_mem",
    "balance_eq_of_mem",
    "balance_nonneg",
    "total_nonneg",
    "mem_keys_credit",
    "nodup_keys_credit",
    "nonneg_credit",
    "wellFormed_credit",
    "keys_debit",
    "wellFormed_debit",
    "wellFormed_transfer",
)


def find_lake() -> str:
    found = shutil.which("lake")
    if found:
        return found
    name = "lake.exe" if os.name == "nt" else "lake"
    candidate = Path.home() / ".elan" / "bin" / name
    if candidate.is_file():
        return str(candidate)
    raise SystemExit("lake not found; install elan or add it to PATH")


def theorem_names() -> list[str]:
    source = LEDGER.read_text()
    missing = [name for name in AUDIT_DECLARATIONS
               if f"theorem {name} " not in source]
    if missing:
        raise SystemExit(f"declarations absent from {LEDGER}: {missing}")
    return list(AUDIT_DECLARATIONS)


def audit() -> dict:
    lake = find_lake()
    names = theorem_names()
    proof = "\n".join(f"#print axioms Budget.{name}" for name in names)
    with tempfile.NamedTemporaryFile(
        "w", suffix=".lean", dir=CONTRACTS, delete=False
    ) as handle:
        handle.write("import Contracts\n\n" + proof + "\n")
        tmp = Path(handle.name)
    try:
        proc = subprocess.run(
            [lake, "env", "lean", tmp.name],
            cwd=CONTRACTS,
            text=True,
            capture_output=True,
        )
    finally:
        tmp.unlink(missing_ok=True)
    if proc.returncode != 0:
        raise SystemExit(f"lean failed:\n{proc.stdout}\n{proc.stderr}")

    theorems: dict[str, list[str]] = {}
    for line in proc.stdout.splitlines():
        match = AXIOM_RE.match(line.strip())
        if match:
            axioms = [a.strip() for a in match.group(2).split(",") if a.strip()]
            theorems[match.group(1).split(".")[-1]] = axioms
        elif line.strip().endswith("does not depend on any axioms"):
            name = line.strip().split("'")[1].split(".")[-1]
            theorems[name] = []

    missing = [name for name in names if name not in theorems]
    if missing:
        raise SystemExit(f"audit output missing declarations: {missing}")

    used = sorted({axiom for axioms in theorems.values() for axiom in axioms})
    violations = sorted(set(used) - set(ALLOWED))
    return {
        "allowed": list(ALLOWED),
        "audited": len(theorems),
        "axiomsUsed": used,
        "ok": not violations,
        "root": "Contracts",
        "theorems": dict(sorted(theorems.items())),
        "violations": violations,
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "lean_toolchain": (CONTRACTS / "lean-toolchain").read_text().strip(),
        "ledger_sha256": hashlib.sha256(LEDGER.read_bytes()).hexdigest(),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--out",
        default=f"audit-logs/axiom-audit-{datetime.now(timezone.utc):%Y-%m-%d}.json",
    )
    args = ap.parse_args()
    result = audit()
    out = ROOT / args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n",
                   encoding="utf-8", newline="\n")
    print(f"wrote {out} ({result['audited']} declarations, ok={result['ok']})")


if __name__ == "__main__":
    main()
