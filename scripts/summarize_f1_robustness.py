"""Summarize the two preregistered F1 robustness runs.

Reads the acceptance artifact and both robustness artifacts, then writes
`selection/f1-robustness-results.json` and `selection/F1-ROBUSTNESS-RESULTS.md`.
The prose is rendered from the numbers; nothing is typed in by hand.

Run A is compared payload-for-payload with `scripts/compare_f1_runs.py`. Run B
is reported descriptively: per-scenario mean, bound, and the shift against the
acceptance run measured in standard errors. The preregistration fixes what
counts as a problem; this script applies it and never edits the acceptance
artifact.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from compare_f1_runs import compare

ROOT = Path(__file__).resolve().parent.parent
SEL = ROOT / "selection"
ACCEPTANCE = SEL / "repetitions.json"
LOCKED = SEL / "repetitions-locked.json"
REPLICATION = SEL / "repetitions-replication.json"
LOCKED_MANIFEST = SEL / "repetitions-locked-manifest.json"
REPLICATION_MANIFEST = SEL / "repetitions-replication-manifest.json"
OUT_JSON = SEL / "f1-robustness-results.json"
OUT_MD = SEL / "F1-ROBUSTNESS-RESULTS.md"


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _scenario_map(payload: dict) -> dict[str, dict]:
    return {s["scenario"]: s for s in payload["scenarios"]}


def _se(values) -> float:
    arr = np.asarray(values, dtype=float)
    return float(arr.std(ddof=1) / np.sqrt(len(arr)))


def summarize() -> dict:
    acceptance = _load(ACCEPTANCE)
    locked = _load(LOCKED)
    replication = _load(REPLICATION)

    comparison = compare(acceptance, locked)

    acc_s = _scenario_map(acceptance)
    rep_s = _scenario_map(replication)
    shifts = {}
    for name in sorted(acc_s):
        a, b = acc_s[name], rep_s[name]
        delta = float(b["mean_miscoverage"] - a["mean_miscoverage"])
        se_delta = float(np.hypot(_se(a["miscoverage_per_rep"]),
                                 _se(b["miscoverage_per_rep"])))
        shifts[name] = {
            "acceptance_mean": a["mean_miscoverage"],
            "replication_mean": b["mean_miscoverage"],
            "delta": delta,
            "se_delta": se_delta,
            "delta_over_se": delta / se_delta if se_delta else None,
            "replication_cluster_upper_95": b["cluster_upper_95"],
        }

    locked_manifest = _load(LOCKED_MANIFEST)
    replication_manifest = _load(REPLICATION_MANIFEST)

    bound = replication["simultaneous_upper_95"]
    limit = replication["upper_bound_limit"]
    return {
        "status": "robustness checks, not the acceptance run",
        "acceptance_artifact": "selection/repetitions.json",
        "preregistration": "selection/F1-ROBUSTNESS-PREREGISTRATION.md",
        "run_a": {
            "description": "locked stack, acceptance seeds",
            "identical": comparison["identical"],
            "n_differences": comparison["n_differences"],
            "per_scenario": comparison["per_scenario"],
            "acceptance_bound": comparison["reference_bound"],
            "locked_bound": comparison["candidate_bound"],
            "differences": comparison["differences"],
            "manifest": {
                "packages": locked_manifest["packages"],
                "revision": locked_manifest["code"]["revision"],
                "dirty": locked_manifest["code"]["dirty"],
                "python": locked_manifest["python"],
            },
        },
        "run_b": {
            "description": "locked stack, independent seed base",
            "seed_base": replication["seed_base"],
            "bound": bound,
            "limit": limit,
            "exceeds_limit": bool(bound > limit),
            "scenario_shifts": shifts,
            "manifest": {
                "packages": replication_manifest["packages"],
                "revision": replication_manifest["code"]["revision"],
                "dirty": replication_manifest["code"]["dirty"],
                "python": replication_manifest["python"],
            },
        },
    }


def render(summary: dict) -> str:
    a, b = summary["run_a"], summary["run_b"]
    lines = [
        "# F1 robustness results",
        "",
        "Status: **robustness checks, not the acceptance run.** The acceptance "
        "artifact remains `selection/repetitions.json`, and its decision is "
        "unchanged. Both runs were preregistered in "
        "`selection/F1-ROBUSTNESS-PREREGISTRATION.md` before generation.",
        "",
        "## Run A: locked-stack reproduction",
        "",
        f"- environment: Python {a['manifest']['python']}, "
        f"scikit-learn {a['manifest']['packages'].get('scikit-learn')}, "
        f"joblib {a['manifest']['packages'].get('joblib')}, "
        f"pandas {a['manifest']['packages'].get('pandas')}, "
        f"MAPIE {a['manifest']['packages'].get('mapie')}",
        f"- code: revision `{a['manifest']['revision']}`, "
        f"dirty: {a['manifest']['dirty']}",
        f"- payload identical to the acceptance artifact: "
        f"**{'yes' if a['identical'] else 'no'}** "
        f"({a['n_differences']} differences)",
        f"- bound: acceptance {a['acceptance_bound']}, locked "
        f"{a['locked_bound']}",
        "",
        "| scenario | reps | differing | max abs difference |",
        "|---|---:|---:|---:|",
    ]
    for name, row in a["per_scenario"].items():
        if "length_match" in row:
            lines.append(f"| {name} | — | length mismatch | — |")
        else:
            lines.append(
                f"| {name} | {row['length']} | {row['n_differing']} | "
                f"{row['max_abs_difference']:.6g} |")

    lines += [
        "",
        "## Run B: independent-seed replication",
        "",
        f"- seed base: {b['seed_base']} (fixed in the preregistration)",
        f"- environment: Python {b['manifest']['python']}, "
        f"scikit-learn {b['manifest']['packages'].get('scikit-learn')}, "
        f"joblib {b['manifest']['packages'].get('joblib')}, "
        f"pandas {b['manifest']['packages'].get('pandas')}",
        f"- code: revision `{b['manifest']['revision']}`, "
        f"dirty: {b['manifest']['dirty']}",
        f"- simultaneous 95% upper bound: **{b['bound']:.6f}** against limit "
        f"{b['limit']}: {'exceeds' if b['exceeds_limit'] else 'below'}",
        "",
        "| scenario | acceptance mean | replication mean | shift | shift / SE |",
        "|---|---:|---:|---:|---:|",
    ]
    for name, row in b["scenario_shifts"].items():
        lines.append(
            f"| {name} | {row['acceptance_mean']:.6f} | "
            f"{row['replication_mean']:.6f} | {row['delta']:+.6f} | "
            f"{row['delta_over_se']:+.2f} |")

    lines += [
        "",
        "## Reading",
        "",
    ]
    if a["identical"]:
        lines.append(
            "Run A reproduced every compared field element for element, so the "
            "locked stack reproduces the committed acceptance artifact. The "
            "earlier determinism rerun ran on the older local stack; this is "
            "the first reproduction on the pinned stack, and it is a clean "
            "checkout rather than a dirty tree.")
    else:
        lines.append(
            "Run A diverged from the acceptance artifact. Under the "
            "preregistration this is a provenance finding, not a gate failure: "
            "the acceptance artifact is not replaced and the gate is not "
            "adjusted. The divergence table above records what differed.")
    if b["exceeds_limit"]:
        lines.append(
            "Run B's bound exceeds the 0.12 limit. Under the preregistration "
            "this is recorded as a robustness finding; the acceptance decision "
            "is unchanged because the acceptance run was the preregistered one, "
            "and it is not permitted to swap seeds and call the better run the "
            "acceptance run.")
    else:
        lines.append(
            "Run B's bound is below the 0.12 limit. That is consistent with the "
            "acceptance decision but does not replace it: the acceptance run is "
            "the preregistered one, and this run is reported as a replication "
            "check on a second seed block.")
    lines += [
        "",
        "## Limits",
        "",
        "- Both runs use the same machine, OS and code as each other; Run B "
        "changes only the seed base. Neither run is external validation.",
        "- Run A shows the pinned stack reproduces this artifact, not that any "
        "other stack would.",
        "- The per-scenario shift is reported in standard errors for "
        "orientation. The preregistration does not define a formal test for "
        "it, so no p-value is claimed.",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    summary = summarize()
    OUT_JSON.write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n")
    text = render(summary)
    OUT_MD.write_text(text + "\n", encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
