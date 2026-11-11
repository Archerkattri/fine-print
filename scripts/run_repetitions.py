"""Run the F1 independent-repetition diagnostic.

A run with fewer than 2,000 repetitions per scenario is a pilot and is
reported as such; it cannot pass the acceptance gate.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

from fineprint.manifest import build_manifest, sha256_json, write_manifest
from fineprint.repetitions import (
    ACCEPTANCE_REPS,
    ALPHA,
    SCENARIOS,
    UPPER_BOUND_LIMIT,
    run_scenario,
    simultaneous_upper_bound,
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

    # Capture code/environment identity before the run: the manifest must
    # describe the state that produced the numbers, not the state at exit.
    manifest = build_manifest(
        command=f"python scripts/run_repetitions.py --reps {args.reps}",
        datasets={"scenarios": sha256_json(
            {name: vars(SCENARIOS[name]) for name in args.scenario})},
        seeds={"seed_base": args.seed_base},
    )

    results = []
    per_rep_mis: dict[str, list[float]] = {}
    for name in args.scenario:
        out = run_scenario(SCENARIOS[name], args.reps, args.seed_base)
        per_rep_mis[name] = out.pop("miscoverage_per_rep")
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

    # The plan asks for simultaneous bounds; a per-scenario 95% bound does
    # not give that, so compute the max-statistic joint bound too.
    simultaneous = (
        simultaneous_upper_bound([per_rep_mis[n] for n in args.scenario])
        if len(args.scenario) > 1 else float("nan")
    )

    payload = {
        "alpha": ALPHA,
        "acceptance_reps": ACCEPTANCE_REPS,
        "upper_bound_limit": UPPER_BOUND_LIMIT,
        "pilot": args.reps < ACCEPTANCE_REPS,
        "seed_base": args.seed_base,
        "simultaneous_upper_95": simultaneous,
        "passes_gate": bool(
            args.reps >= ACCEPTANCE_REPS
            and not math.isnan(simultaneous)
            and simultaneous <= UPPER_BOUND_LIMIT
        ),
        "scenarios": results,
    }
    out_path = ROOT / args.out
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")

    manifest["outputs"] = {"results": args.out, "pilot": payload["pilot"]}
    write_manifest(ROOT / "selection" / "repetitions-manifest.json", manifest)

    lines = [
        "# F1 repetition diagnostic",
        "",
        f"- alpha: {ALPHA}; acceptance repetitions: {ACCEPTANCE_REPS}; "
        f"upper-bound limit: {UPPER_BOUND_LIMIT}",
        f"- run: {'PILOT (cannot pass)' if payload['pilot'] else 'acceptance'}",
        f"- seed base: {args.seed_base}",
        f"- simultaneous (max-statistic) 95% upper bound across scenarios: "
        f"{'n/a' if math.isnan(simultaneous) else f'{simultaneous:.4f}'} "
        f"-> {'pass' if payload['passes_gate'] else 'not established'}",
        "",
        "| scenario | reps | mean miscoverage | upper 95% (cluster) | "
        "P(miscoverage<=alpha) upper 95% | winners | gate |",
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
        "share a fitted procedure and are not independent. The acceptance",
        "statistic is the simultaneous max-statistic bound above: resampling",
        "repetitions and taking the largest scenario mean gives an approximate",
        "joint 95% bound (bootstrap percentile, 10,000 draws) on the event",
        "that every scenario's mean miscoverage is at most the value.",
        "Per-scenario 95% columns do not substitute for it.",
        "The fourth column bounds P(one repetition's miscoverage <= alpha),",
        "which for a well-calibrated procedure sits near 0.5, so a value near",
        "0.6 is expected, not a failure and not a miscoverage bound.",
        "",
    ]
    (ROOT / "selection" / "REPETITIONS.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
