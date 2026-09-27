"""Run the FULL P1 prospective protocol -> selection/PROSPECTIVE[-haus].md."""
import argparse
from pathlib import Path

from fineprint.prospective import (
    _score_table,
    bootstrap_cis,
    load_dataset,
    locked_final_eval,
    prospective_splits,
    run_prospective,
    winners_by_seed,
)

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", default="diabetes",
                    choices=("diabetes", "house_16H"))
    args = ap.parse_args()
    out = run_prospective(dataset=args.dataset)

    def table(name, tab):
        lines = [f"## {name} table\n",
                 "| cand | coverage | mean_width | n_test |",
                 "|---|---|---|---|"]
        for c, m in tab.items():
            lines.append(f"| {c} | {m['coverage']:.3f} | {m['mean_width']:.1f} "
                         f"| {m['n_test']} |")
        return "\n".join(lines) + "\n"

    rep = (
        "# P1 prospective calibration gate\n\n"
        f"- dataset: {out['dataset']}; seed: {out['seed']}; "
        f"split sha256: {out['split_sha256']}\n"
        f"- n: {out['n']}; confidence level: {out['confidence_level']}; "
        f"coverage floor: {out['coverage_floor']}\n"
        f"- dev rank: {out['dev_rank']}; select rank: {out['select_rank']}\n"
        f"- winner (on select): {out['winner']}; "
        f"dev-winner stable: {out['winner_stable']}\n"
        f"- LOCKED FINAL: coverage={out['final']['coverage']:.3f} "
        f"width={out['final']['mean_width']:.1f} "
        f"n_test={out['final']['n_test']} (single evaluation)\n"
        f"- ECE baseline (logreg, binarized, dev): "
        f"{out['ece_baseline']['ece']:.4f} "
        f"n_test={out['ece_baseline']['n_test']}\n\n"
        + table("Dev", out["dev_table"])
        + "\n" + table("Select", out["select_table"])
        + "\n" + ci_section(args.dataset, out)
        + "\n" + seed_section(args.dataset))
    suffix = "" if args.dataset == "diabetes" else "-HOUSE16H"
    (ROOT / "selection" / f"PROSPECTIVE{suffix}.md").write_text(rep)
    print(rep)


def ci_section(dataset: str, out: dict) -> str:
    """Bootstrap CIs: winner final + select-split width CIs per candidate.

    Recomputes rows deterministically (same seeds as run_prospective);
    values match the tables above by construction.
    """
    seed = out["seed"]
    X, y = load_dataset(dataset)
    splits = prospective_splits(seed, len(X))
    sel_rows = _score_table(X, y, splits["select"], seed + 10, return_rows=True)
    fin_rows = locked_final_eval(X, y, splits, out["winner"], seed,
                                 return_rows=True)
    fin_ci = bootstrap_cis(fin_rows["rows"])
    c, w = fin_ci["coverage"], fin_ci["mean_width"]
    lines = [
        "## Bootstrap CIs (95%, 2000 resamples)",
        "",
        f"- winner final coverage: {c[0]:.3f} [{c[1]:.3f}, {c[2]:.3f}]",
        f"- winner final mean width: {w[0]:.1f} [{w[1]:.1f}, {w[2]:.1f}]",
        "",
        "| select cand | width | 95% CI | coverage | 95% CI |",
        "|---|---|---|---|---|",
    ]
    for cand, m in sel_rows.items():
        ci = bootstrap_cis(m["rows"])
        cc, ww = ci["coverage"], ci["mean_width"]
        lines.append(
            f"| {cand} | {ww[0]:.1f} | [{ww[1]:.1f}, {ww[2]:.1f}] | "
            f"{cc[0]:.3f} | [{cc[1]:.3f}, {cc[2]:.3f}] |")
    lines += [
        "",
        "Note: split-conformal widths are constant across rows (one quantile",
        "shift), so within-test width CIs are points by construction. Selection",
        "uncertainty lives in the coverage CIs (wide at n=22, tight at n=2848)",
        "and in the across-split rank (in)stability above.",
        "",
    ]
    return "\n".join(lines)


def seed_section(dataset: str) -> str:
    """Select-split winners across 5 split-seeds: stability quantified."""
    out = winners_by_seed(dataset)
    seeds = [k for k in out if k != "win_counts"]
    lines = [
        "## Seed stability (select-split winner per repartition)",
        "",
        "| seed | winner | rank |",
        "|---|---|---|",
    ]
    for s in seeds:
        lines.append(
            f"| {s} | {out[s]['winner']} | {','.join(out[s]['select_rank'])} |")
    lines += ["",
              f"- win counts: {out['win_counts']} "
              f"(n_seeds={len(seeds)})",
              ""]
    return "\n".join(lines)
    suffix = "" if args.dataset == "diabetes" else "-HOUSE16H"
    (ROOT / "selection" / f"PROSPECTIVE{suffix}.md").write_text(rep)
    print(rep)


if __name__ == "__main__":
    main()
