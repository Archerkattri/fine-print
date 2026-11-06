"""Run the F1 independent-repetition diagnostic.

A run with fewer than 2,000 repetitions per scenario is a pilot and is
reported as such; it cannot pass the acceptance gate.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from fineprint.manifest import build_manifest, sha256_json, write_manifest
from fineprint.repetitions import (
    ACCEPTANCE_REPS,
    ALPHA,
    SCENARIOS,
    UPPER_BOUND_LIMIT,
    run_scenario,
)

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=100)
    ap.add_argument("--scenario", nargs="*", default=list(SCENARIOS))
    ap.add_argument("--seed-base", type=int, default=20261105)
    ap.add_argument("--out", default="selection/repetitions.json")
    args = ap.parse_args()

    if args.reps < 1:
        raise SystemExit("--reps must be positive")
    unknown = [s for s in args.scenario if s not in SCENARIOS]
    if unknown:
        raise SystemExit(f"unknown scenarios: {unknown}")

    results = []
    for name in args.scenario:
        out = run_scenario(SCENARIOS[name], args.reps, args.seed_base)
        out.pop("per_rep")
        out["passes_gate"] = bool(
            args.reps >= ACCEPTANCE_REPS
            and out["cluster_upper_95"] <= UPPER_BOUND_LIMIT
        )
        results.append(out)
        print(
            f"{name}: reps={args.reps} mean_miscoverage="
            f"{out['mean_miscoverage']:.4f} upper95="
            f"{out['cluster_upper_95']:.4f} winners={out['winners']}"
        )

    payload = {
        "alpha": ALPHA,
        "acceptance_reps": ACCEPTANCE_REPS,
        "upper_bound_limit": UPPER_BOUND_LIMIT,
        "pilot": args.reps < ACCEPTANCE_REPS,
        "seed_base": args.seed_base,
        "scenarios": results,
    }
    out_path = ROOT / args.out
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")

    manifest = build_manifest(
        command=f"python scripts/run_repetitions.py --reps {args.reps}",
        datasets={"scenarios": sha256_json(
            {name: vars(SCENARIOS[name]) for name in args.scenario})},
        seeds={"seed_base": args.seed_base},
        outputs={"results": args.out, "pilot": payload["pilot"]},
    )
    write_manifest(ROOT / "selection" / "repetitions-manifest.json", manifest)

    lines = [
        "# F1 repetition diagnostic",
        "",
        f"- alpha: {ALPHA}; acceptance repetitions: {ACCEPTANCE_REPS}; "
        f"upper-bound limit: {UPPER_BOUND_LIMIT}",
        f"- run: {'PILOT (cannot pass)' if payload['pilot'] else 'acceptance'}",
        f"- seed base: {args.seed_base}",
        "",
        "| scenario | reps | mean miscoverage | upper 95% (cluster) | "
        "upper 95% (binomial) | winners | gate |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in results:
        lines.append(
            f"| {r['scenario']} | {r['reps']} | {r['mean_miscoverage']:.4f} | "
            f"{r['cluster_upper_95']:.4f} | {r['binomial_upper_95']:.4f} | "
            f"{r['winners']} | {'pass' if r['passes_gate'] else 'not established'} |"
        )
    lines += [
        "",
        "Repetitions are independent fresh draws; rows inside one repetition",
        "share a fitted procedure and are not independent. The cluster bound",
        "bootstraps repetition-level miscoverage; the binomial column is a",
        "conservative reference. Neither is a substitute for the full",
        "2,000-repetition acceptance run.",
        "",
    ]
    (ROOT / "selection" / "REPETITIONS.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
