"""Compare two F1 repetition artifacts payload-for-payload.

Run A of the robustness preregistration (`selection/F1-ROBUSTNESS-PREREGISTRATION.md`)
asks whether the locked environment reproduces `selection/repetitions.json`
element for element. This script answers that from the two JSON payloads and
prints a machine-readable summary; it never edits either artifact.

    python scripts/compare_f1_runs.py                    # locked run vs acceptance
    python scripts/compare_f1_runs.py --reference selection/repetitions.json \
        --candidate selection/repetitions-replication.json

Exit status is 0 when every compared field matches, 1 otherwise. The manifest
is deliberately not compared: it records wall-clock time and the launching
command, which differ between runs. Everything that describes the result is
compared, including the full per-repetition miscoverage array.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_REFERENCE = ROOT / "selection" / "repetitions.json"
DEFAULT_CANDIDATE = ROOT / "selection" / "repetitions-locked.json"

TOP_LEVEL = ("acceptance_reps", "alpha", "bound_rule", "seed_base",
             "simultaneous_upper_95", "upper_bound_limit", "passes_gate")
SCENARIO_FIELDS = ("reps", "n", "p", "mean_miscoverage", "median_miscoverage",
                   "mean_width", "cluster_upper_95", "binomial_upper_95",
                   "passes_gate", "kind")


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _scenario_index(payload: dict) -> dict[str, dict]:
    return {s["scenario"]: s for s in payload["scenarios"]}


def compare(reference: dict, candidate: dict) -> dict:
    diffs: list[dict] = []

    for field in TOP_LEVEL:
        a, b = reference.get(field), candidate.get(field)
        if a != b:
            diffs.append({"scope": "top", "field": field, "reference": a,
                          "candidate": b})

    ref_s, cand_s = _scenario_index(reference), _scenario_index(candidate)
    if set(ref_s) != set(cand_s):
        diffs.append({"scope": "scenarios", "field": "names",
                      "reference": sorted(ref_s), "candidate": sorted(cand_s)})

    per_scenario = {}
    for name in sorted(set(ref_s) & set(cand_s)):
        a, b = ref_s[name], cand_s[name]
        for field in SCENARIO_FIELDS:
            if a.get(field) != b.get(field):
                diffs.append({"scope": name, "field": field,
                              "reference": a.get(field),
                              "candidate": b.get(field)})

        ra = [float(v) for v in a.get("miscoverage_per_rep", [])]
        rb = [float(v) for v in b.get("miscoverage_per_rep", [])]
        if len(ra) != len(rb):
            diffs.append({"scope": name, "field": "miscoverage_per_rep:length",
                          "reference": len(ra), "candidate": len(rb)})
            per_scenario[name] = {"length_match": False}
            continue
        n_diff = sum(1 for x, y in zip(ra, rb) if x != y)
        max_diff = max((abs(x - y) for x, y in zip(ra, rb)), default=0.0)
        per_scenario[name] = {
            "length": len(ra),
            "n_differing": n_diff,
            "max_abs_difference": max_diff,
        }
        if n_diff:
            first = next(i for i, (x, y) in enumerate(zip(ra, rb)) if x != y)
            diffs.append({"scope": name,
                          "field": "miscoverage_per_rep",
                          "n_differing": n_diff,
                          "first_index": first,
                          "reference": ra[first],
                          "candidate": rb[first]})

    return {
        "identical": not diffs,
        "n_differences": len(diffs),
        "differences": diffs,
        "per_scenario": per_scenario,
        "reference_bound": reference.get("simultaneous_upper_95"),
        "candidate_bound": candidate.get("simultaneous_upper_95"),
        "upper_bound_limit": candidate.get("upper_bound_limit"),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reference", default=str(DEFAULT_REFERENCE))
    ap.add_argument("--candidate", default=str(DEFAULT_CANDIDATE))
    args = ap.parse_args()

    reference = _load(Path(args.reference))
    candidate = _load(Path(args.candidate))
    report = compare(reference, candidate)

    print(f"reference: {Path(args.reference).as_posix()}")
    print(f"candidate: {Path(args.candidate).as_posix()}")
    print(f"identical: {report['identical']} "
          f"({report['n_differences']} differences)")
    for name, row in report["per_scenario"].items():
        if "length_match" in row:
            print(f"  {name}: length mismatch")
        else:
            print(f"  {name}: {row['length']} reps, "
                  f"{row['n_differing']} differ, "
                  f"max |diff| {row['max_abs_difference']:.6g}")
    print(f"bound: reference {report['reference_bound']}, "
          f"candidate {report['candidate_bound']}, "
          f"limit {report['upper_bound_limit']}")
    for diff in report["differences"][:10]:
        print("  difference:", json.dumps(diff, sort_keys=True))
    return 0 if report["identical"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
