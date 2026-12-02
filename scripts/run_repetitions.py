"""Run the F1 independent-repetition diagnostic.

A run with fewer than 2,000 repetitions per scenario is a pilot and is
reported as such; it cannot pass the acceptance gate.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

from fineprint.manifest import (
    build_manifest,
    display_path,
    sha256_json,
    write_manifest,
)
from fineprint.prospective import CANDIDATES
from fineprint.repetitions import (
    ACCEPTANCE_REPS,
    ALPHA,
    SCENARIOS,
    UPPER_BOUND_LIMIT,
    run_scenario,
    simultaneous_upper_bound,
)

ROOT = Path(__file__).resolve().parent.parent
CANONICAL_OUT = ROOT / "selection" / "repetitions.json"
CANONICAL_MD = ROOT / "selection" / "REPETITIONS.md"
CANONICAL_MANIFEST = ROOT / "selection" / "repetitions-manifest.json"


def _resolve(path: str) -> Path:
    p = Path(path)
    return p if p.is_absolute() else ROOT / p


def resolve_outputs(
    out: str, md: str | None, manifest: str | None
) -> tuple[Path, Path, Path]:
    """Resolve (results, markdown, manifest) paths for one run.

    Only the canonical run writes into `selection/`. Any other `--out` puts the
    markdown and manifest beside it, so a timing pilot cannot overwrite the
    acceptance report and its manifest.
    """
    out_path = _resolve(out)
    canonical = out_path.resolve() == CANONICAL_OUT.resolve()
    md_path = (
        _resolve(md) if md
        else CANONICAL_MD if canonical
        else out_path.with_suffix(".md")
    )
    manifest_path = (
        _resolve(manifest) if manifest
        else CANONICAL_MANIFEST if canonical
        else out_path.with_name(out_path.stem + "-manifest.json")
    )
    return out_path, md_path, manifest_path


def format_winners(counts: dict[str, int]) -> str:
    """Render the winner counts in candidate order.

    The payload is stored with sorted keys, so a round trip through the JSON
    would otherwise reorder this column and break render equality against the
    report written by the original run.
    """
    order = {name: i for i, name in enumerate(CANDIDATES)}
    names = sorted(counts, key=lambda k: (order.get(k, len(order)), k))
    return "{" + ", ".join(f"'{name}': {counts[name]}" for name in names) + "}"


def render_report(payload: dict, results: list[dict], seed_base: int,
                  simultaneous: float, label: str) -> str:
    """Render the markdown for one run from its stored results."""
    lines = [
        "# F1 repetition diagnostic",
        "",
        f"- alpha: {ALPHA}; acceptance repetitions: {ACCEPTANCE_REPS}; "
        f"upper-bound limit: {UPPER_BOUND_LIMIT}",
        f"- run: {label}",
        f"- seed base: {seed_base}",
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
            f"{format_winners(r['winners'])} | "
            f"{'pass' if r['passes_gate'] else 'not established'} |"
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
        "Per-repetition miscoverage values are stored in this JSON",
        "(`scenarios[].miscoverage_per_rep`, six decimals), so the bound can be",
        "recomputed from the artifact alone; `scripts/audit_f1_bound.py` does",
        "that with independent methods and a different bootstrap seed.",
        "",
    ]
    return "\n".join(lines) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=100)
    ap.add_argument("--scenario", nargs="*", default=list(SCENARIOS))
    ap.add_argument("--seed-base", type=int, default=20261105)
    ap.add_argument("--out", default="selection/repetitions.json")
    ap.add_argument(
        "--md",
        default=None,
        help="markdown output; defaults beside --out, so a pilot cannot "
        "overwrite the acceptance report",
    )
    ap.add_argument(
        "--manifest",
        default=None,
        help="manifest output; defaults beside --out for the same reason",
    )
    ap.add_argument(
        "--label",
        default=None,
        help="run label in the markdown; defaults to pilot/acceptance",
    )
    ap.add_argument(
        "--render-only",
        action="store_true",
        help="rebuild the markdown from an existing --out JSON without rerunning",
    )
    args = ap.parse_args()

    out_path, md_path, manifest_path = resolve_outputs(
        args.out, args.md, args.manifest)

    if args.render_only:
        payload = json.loads(out_path.read_text(encoding="utf-8"))
        label = args.label or (
            "PILOT (cannot pass)" if payload["pilot"] else "acceptance")
        text = render_report(
            payload, payload["scenarios"], payload["seed_base"],
            payload["simultaneous_upper_95"], label)
        md_path.write_text(text, encoding="utf-8", newline="\n")
        print(text)
        print(f"\nwrote {md_path}")
        return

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
        # Persist the per-repetition values: without them the simultaneous
        # bound cannot be recomputed or audited from this artifact.
        out["miscoverage_per_rep"] = [round(v, 6) for v in per_rep_mis[name]]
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
        "bound_rule": (
            "max-statistic percentile bootstrap over repetition resamples, "
            "10000 draws, 95th percentile of the largest scenario mean"
        ),
        "passes_gate": bool(
            args.reps >= ACCEPTANCE_REPS
            and not math.isnan(simultaneous)
            and simultaneous <= UPPER_BOUND_LIMIT
        ),
        "scenarios": results,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n")

    manifest["outputs"] = {
        "results": display_path(out_path),
        "markdown": display_path(md_path),
        "pilot": payload["pilot"],
    }
    write_manifest(manifest_path, manifest)

    label = args.label or (
        "PILOT (cannot pass)" if payload["pilot"] else "acceptance")
    text = render_report(payload, results, args.seed_base, simultaneous, label)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(text, encoding="utf-8", newline="\n")
    print(text)
    print(f"\nwrote {out_path}\nwrote {md_path}\nwrote {manifest_path}")


if __name__ == "__main__":
    main()
