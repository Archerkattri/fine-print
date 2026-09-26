"""Run the FULL P1 prospective protocol -> selection/PROSPECTIVE[-haus].md."""
import argparse
from pathlib import Path

from fineprint.prospective import run_prospective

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
        + "\nFinal n~110 -> binomial se ~2.8pp; read coverage accordingly.\n")
    suffix = "" if args.dataset == "diabetes" else "-HOUSE16H"
    (ROOT / "selection" / f"PROSPECTIVE{suffix}.md").write_text(rep)
    print(rep)


if __name__ == "__main__":
    main()
