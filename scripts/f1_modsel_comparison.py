"""F1 comparator: the repository protocol vs selection-aware conformal.

This is a *new experiment*, not a change to the F1 gate. It replays three
protocols on the same four preregistered scenarios and the same 2,000
repetitions:

- ``repo``: the committed F1 protocol. Select a candidate on the dev+select
  pool, refit the winner on that pool, calibrate on the untouched calibration
  rows, evaluate once on final rows. Its replay is anchored to
  ``selection/repetitions.json``.
- ``yk``: pretrain the three candidates on the same pool, select the one with
  the smallest split-conformal quantile on the calibration rows, and
  calibrate on those same rows with no selection correction (the naive-reuse
  control).
- ``modsel``: the ModSel-CP residual-score construction of Liang, Zhu &
  Barber (2026) on the same pretrained models and the same calibration rows.

The point is to measure whether the repository's separate-selection design is
leaving width on the table, and what a finite-sample-valid selection-aware
procedure costs. It is not a gate: F1's acceptance statistic is unchanged.
"""
from __future__ import annotations

import argparse
import json
import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

# Keep BLAS single-threaded inside workers; the parallelism is over repetitions.
for _var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_var, "1")

import numpy as np

from fineprint.diabetes_conformal import conformal_fit_eval
from fineprint.manifest import (
    build_manifest,
    display_path,
    sha256_json,
    write_manifest,
)
from fineprint.modsel import (
    conformal_rank,
    modsel_candidates,
    modsel_covered,
    rank_pair,
    union_length,
    yk_baseline,
)
from fineprint.prospective import CANDIDATES, make_estimator, rank_candidates
from fineprint.repetitions import (
    ACCEPTANCE_REPS,
    ALPHA,
    SCENARIOS,
    UPPER_BOUND_LIMIT,
    cluster_upper_bound,
    role_indices,
    simultaneous_upper_bound,
)

ROOT = Path(__file__).resolve().parent.parent
CANONICAL_OUT = ROOT / "selection" / "modsel-comparison.json"
CANONICAL_MD = ROOT / "selection" / "MODSEL-COMPARISON.md"
CANONICAL_MANIFEST = ROOT / "selection" / "modsel-comparison-manifest.json"
ANCHOR = ROOT / "selection" / "repetitions.json"


def _resolve(path: str) -> Path:
    p = Path(path)
    return p if p.is_absolute() else ROOT / p


def resolve_outputs(
    out: str, md: str | None, manifest: str | None
) -> tuple[Path, Path, Path]:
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


def one_rep(scenario_name: str, rep: int, seed_base: int) -> dict:
    """Run all three protocols on one fresh draw."""
    scenario = SCENARIOS[scenario_name]
    seed = seed_base + rep
    X, y = scenario.draw(seed)
    roles = role_indices(len(X), seed + 1)
    pool = np.sort(np.concatenate([roles["dev"], roles["select"]]))
    cal, fin = roles["calibration"], roles["final"]
    y_cal, y_fin = y[cal], y[fin]

    # Repository selection: exactly the committed procedure.
    select_table = {
        name: conformal_fit_eval(
            X[pool], y[pool], make_estimator(name),
            seed_tr=seed + 2, seed_cf=seed + 3,
        )
        for name in CANDIDATES
    }
    winner_repo = rank_candidates(select_table)[0]

    # Pretrained models for the two hold-out selectors: same training pool,
    # same deterministic estimators, so the repo winner's refit is one of them.
    n_cal = len(cal)
    k = conformal_rank(n_cal, ALPHA)
    s_lo: dict[str, float] = {}
    s_hi: dict[str, float] = {}
    pred_cal: dict[str, np.ndarray] = {}
    pred_fin: dict[str, np.ndarray] = {}
    for name in CANDIDATES:
        model = make_estimator(name).fit(X[pool], y[pool])
        pred_cal[name] = model.predict(X[cal])
        pred_fin[name] = model.predict(X[fin])
        lo, hi = rank_pair(np.sort(np.abs(y_cal - pred_cal[name])), k)
        s_lo[name] = lo
        s_hi[name] = hi

    # Repository: plain split conformal at the winner's own threshold.
    q_repo = s_hi[winner_repo]
    lo_repo = pred_fin[winner_repo] - q_repo
    hi_repo = pred_fin[winner_repo] + q_repo
    mis_repo = float(1.0 - np.mean((y_fin >= lo_repo) & (y_fin <= hi_repo)))
    wid_repo = float(np.mean(hi_repo - lo_repo))

    # YK-baseline: same selection on the hold-out, no correction.
    winner_yk, u = yk_baseline(s_hi)
    lo_yk = pred_fin[winner_yk] - u
    hi_yk = pred_fin[winner_yk] + u
    mis_yk = float(1.0 - np.mean((y_fin >= lo_yk) & (y_fin <= hi_yk)))
    wid_yk = float(np.mean(hi_yk - lo_yk))

    # ModSel-CP: union over every candidate that could have won.
    filtered, u_ms = modsel_candidates(s_lo, s_hi)
    centers = np.stack([pred_fin[name] for name in filtered])
    covered_ms = np.array(
        [modsel_covered(float(yv), centers[:, i], u_ms)
         for i, yv in enumerate(y_fin)],
        dtype=bool,
    )
    mis_ms = float(1.0 - covered_ms.mean())
    wid_ms = float(np.mean(
        [union_length(centers[:, i], u_ms) for i in range(len(y_fin))]
    ))

    return {
        "scenario": scenario_name,
        "rep": rep,
        "seed": seed,
        "winner_repo": winner_repo,
        "winner_yk": winner_yk,
        "filtered": filtered,
        "n_filtered": len(filtered),
        "u": u_ms,
        "repo": {"miscoverage": mis_repo, "mean_width": wid_repo},
        "yk": {"miscoverage": mis_yk, "mean_width": wid_yk},
        "modsel": {"miscoverage": mis_ms, "mean_width": wid_ms},
    }


def _task(args: tuple[str, int, int]) -> dict:
    return one_rep(*args)


def paired_bootstrap_ci(values, confidence: float = 0.95,
                        n_boot: int = 10_000, seed: int = 0) -> list[float]:
    """Two-sided percentile bootstrap over independent repetitions."""
    values = np.asarray(values, dtype=float)
    rng = np.random.default_rng(seed)
    n = len(values)
    means = np.empty(n_boot)
    for b in range(n_boot):
        means[b] = values[rng.integers(0, n, n)].mean()
    alpha = 100 * (1.0 - confidence) / 2.0
    return [float(np.percentile(means, alpha)),
            float(np.percentile(means, 100.0 - alpha))]


def stratified_bootstrap_ci(groups, confidence: float = 0.95,
                            n_boot: int = 10_000, seed: int = 0) -> list[float]:
    """Pooled interval with scenarios as fixed strata.

    Repetitions are independent within a scenario, but the four scenarios are
    fixed designs, not a sample from a scenario population. Resampling whole
    repetitions inside each scenario and then averaging the scenario means
    keeps that structure; pooling all scenario-repetition pairs would treat
    them as exchangeable and understate the between-scenario component.
    """
    arrays = [np.asarray(g, dtype=float) for g in groups]
    rng = np.random.default_rng(seed)
    means = np.empty(n_boot)
    for b in range(n_boot):
        means[b] = np.mean([
            a[rng.integers(0, len(a), len(a))].mean() for a in arrays])
    alpha = 100 * (1.0 - confidence) / 2.0
    return [float(np.percentile(means, alpha)),
            float(np.percentile(means, 100.0 - alpha))]


def summarize(rows: list[dict], seed_base: int) -> dict:
    procedures = ("repo", "yk", "modsel")
    out: dict = {"n": len(rows), "procedures": {}}
    for proc in procedures:
        mis = np.array([r[proc]["miscoverage"] for r in rows], dtype=float)
        wid = np.array([r[proc]["mean_width"] for r in rows], dtype=float)
        out["procedures"][proc] = {
            "mean_miscoverage": float(mis.mean()),
            "miscoverage_se": float(mis.std(ddof=1) / np.sqrt(len(mis))),
            "cluster_upper_95": cluster_upper_bound(mis, seed=seed_base),
            "mean_width": float(wid.mean()),
            "mean_width_se": float(wid.std(ddof=1) / np.sqrt(len(wid))),
            "miscoverage_per_rep": [round(float(v), 6) for v in mis],
            "mean_width_per_rep": [float(v) for v in wid],
        }
    for a, b in (("modsel", "repo"), ("modsel", "yk"), ("yk", "repo")):
        diff = np.array(
            [r[a]["mean_width"] - r[b]["mean_width"] for r in rows],
            dtype=float,
        )
        rel = diff / np.array([r[b]["mean_width"] for r in rows], dtype=float)
        out[f"{a}_minus_{b}"] = {
            "mean_width_diff": float(diff.mean()),
            "mean_width_diff_ci95": paired_bootstrap_ci(diff, seed=seed_base),
            "mean_relative_diff": float(rel.mean()),
            "mean_relative_diff_ci95": paired_bootstrap_ci(rel, seed=seed_base),
        }
    out["filtered_counts"] = {
        str(n): sum(1 for r in rows if r["n_filtered"] == n)
        for n in sorted({r["n_filtered"] for r in rows})
    }
    out["winner_counts"] = {
        proc: {name: sum(1 for r in rows if r[f"winner_{proc}"] == name)
               for name in CANDIDATES}
        for proc in ("repo", "yk")
    }
    out["filtered_members"] = {
        name: sum(1 for r in rows if name in r["filtered"])
        for name in CANDIDATES
    }
    return out


def anchor_check(summary: dict, anchor: dict) -> dict:
    """Compare the replayed repository protocol to the committed artifact."""
    stored = {s["scenario"]: s for s in anchor["scenarios"]}
    out: dict = {}
    for name, s in summary.items():
        a = stored[name]
        mis = np.asarray(s["procedures"]["repo"]["miscoverage_per_rep"])
        n = len(mis)
        stored_mis = np.asarray(a["miscoverage_per_rep"])[:n]
        full = n == a["reps"]
        mis_diff = float(np.max(np.abs(mis - stored_mis)))
        width_diff = float(
            s["procedures"]["repo"]["mean_width"] - a["mean_width"])
        out[name] = {
            "n_compared": n,
            "full_run": full,
            "max_abs_miscoverage_diff": mis_diff,
            "mean_width_diff": width_diff,
            "ok": mis_diff == 0.0 and (not full or abs(width_diff) < 1e-9),
        }
    out["ok"] = all(v["ok"] for k, v in out.items() if k != "ok")
    out["full_run"] = all(v["full_run"] for k, v in out.items() if k != "ok")
    return out


def fmt(x: float, nd: int = 3) -> str:
    return f"{x:.{nd}f}"


def render(payload: dict) -> str:
    scen = payload["scenarios"]
    # Canonical scenario order so a render from the JSON (where keys are
    # sorted) matches a render from the in-memory run payload.
    names = [name for name in SCENARIOS if name in scen]
    n_scen = len(names)
    procs = ("repo", "yk", "modsel")
    label = {"repo": "repo (F1)", "yk": "YK-baseline", "modsel": "ModSel-CP"}

    sim = payload["simultaneous"]
    lines = [
        "# F1 comparator: repository protocol vs selection-aware conformal",
        "",
        "Status: **new diagnostic experiment, not a gate change.** F1's "
        "acceptance statistic is unchanged. This report asks a different "
        "question: on the same draws, how do three selection-and-calibration "
        "protocols compare in coverage and width?",
        "",
        f"- alpha: {ALPHA}; repetitions per scenario: {payload['reps']} "
        f"(acceptance is {ACCEPTANCE_REPS}); seed base: {payload['seed_base']}",
        "- scenarios: " + ", ".join(f"`{n}`" for n in names),
        "- `repo`: select on dev+select, refit on that pool, calibrate on the "
        "untouched calibration rows (the committed F1 protocol)",
        "- `yk`: pretrain on dev+select, select the smallest split-conformal "
        "quantile on calibration, calibrate on the same rows, no correction",
        "- `modsel`: same pretrained models and hold-out, ModSel-CP "
        "residual-score union (Liang, Zhu & Barber 2026)",
        "",
        "## Anchor: the replay reproduces the committed F1 artifact",
        "",
    ]
    a = payload["anchor"]
    if a:
        lines += [
            "| scenario | max abs miscoverage diff | mean width diff |",
            "|---|---:|---:|",
        ]
        for n in names:
            lines.append(
                f"| {n} | {a[n]['max_abs_miscoverage_diff']:.1e} | "
                f"{a[n]['mean_width_diff']:+.1e} |")
        lines += [
            "",
            (("The replay matches the committed per-repetition miscoverage "
              "exactly and the committed mean width to floating-point "
              "tolerance, so the three protocols are compared on the same "
              "draws as the F1 gate.")
             if a.get("full_run") else
             (f"The replay matches the committed per-repetition miscoverage "
              f"exactly on the first {a[names[0]]['n_compared']} repetitions; "
              "the width anchor is deferred because this is a pilot."))
            if a["ok"] else
            ("**The replay does not reproduce the committed artifact; the "
             "comparison below is not anchored and should not be read as an F1 "
             "result.**"),
            "",
        ]
    else:
        lines += [
            "No committed F1 artifact was available for the requested "
            "scenarios, so the replay could not be anchored.",
            "",
        ]
    lines += [
        "## Coverage and width",
        "",
        "| scenario | protocol | mean miscoverage (se) | upper 95% (cluster) | "
        "mean width (se) |",
        "|---|---|---:|---:|---:|",
    ]
    for n in names:
        for p in procs:
            s = scen[n]["procedures"][p]
            lines.append(
                f"| {n} | {label[p]} | {fmt(s['mean_miscoverage'], 4)} "
                f"({fmt(s['miscoverage_se'], 4)}) | "
                f"{fmt(s['cluster_upper_95'], 4)} | "
                f"{fmt(s['mean_width'])} ({fmt(s['mean_width_se'], 3)}) |")

    lines += [
        "",
        "Simultaneous (max-statistic) 95% upper bound across the four "
        "scenarios, computed the same way as the F1 gate but reported here as "
        "a diagnostic per protocol:",
        "",
        "| protocol | simultaneous upper 95% | <= 0.12? |",
        "|---|---:|---|",
    ]
    for p in procs:
        lines.append(
            f"| {label[p]} | {fmt(sim[p], 4)} | "
            f"{'yes' if sim[p] <= UPPER_BOUND_LIMIT else 'no'} |")

    lines += [
        "",
        "## Paired width differences",
        "",
        "Per-repetition width differences, so the draws are paired. A "
        "negative difference means the first protocol is narrower.",
        "",
        "| scenario | comparison | mean diff | 95% CI | mean relative | "
        "95% CI |",
        "|---|---|---:|---|---:|---|",
    ]
    for n in names:
        for key, lab in (("modsel_minus_repo", "ModSel - repo"),
                         ("modsel_minus_yk", "ModSel - YK"),
                         ("yk_minus_repo", "YK - repo")):
            d = scen[n][key]
            lo, hi = d["mean_width_diff_ci95"]
            rlo, rhi = d["mean_relative_diff_ci95"]
            lines.append(
                f"| {n} | {lab} | {fmt(d['mean_width_diff'], 4)} | "
                f"[{fmt(lo, 4)}, {fmt(hi, 4)}] | "
                f"{100 * d['mean_relative_diff']:+.2f}% | "
                f"[{100 * rlo:+.2f}%, {100 * rhi:+.2f}%] |")

    pooled = payload["pooled"]
    lo, hi = pooled["modsel_minus_repo"]["mean_relative_diff_ci95"]
    lines += [
        "",
        f"Pooled over all {n_scen} scenarios (relative difference computed "
        "within each repetition, averaged within scenario, then across the "
        "scenarios): ModSel-CP is "
        f"{100 * pooled['modsel_minus_repo']['mean_relative_diff']:+.2f}% "
        f"relative width against the repository protocol, 95% CI "
        f"[{100 * lo:+.2f}%, {100 * hi:+.2f}%].",
        "",
        "## Selection behaviour",
        "",
        "| scenario | repo winners | YK winners | mean candidates in "
        "ModSel set |",
        "|---|---|---|---:|",
    ]
    for n in names:
        w = scen[n]["winner_counts"]
        lines.append(
            f"| {n} | "
            + ", ".join(f"{k} {w['repo'][k]}" for k in CANDIDATES
                        if w["repo"].get(k))
            + " | "
            + ", ".join(f"{k} {w['yk'][k]}" for k in CANDIDATES
                        if w["yk"].get(k))
            + f" | {fmt(scen[n]['mean_n_filtered'], 2)} |")

    lines += ["", "## What this establishes", ""]
    # Miscoverage above alpha is undercoverage. The one-sided cluster bound
    # tests the opposite direction (mean miscoverage below alpha).
    yk_under = [
        n for n in names
        if (scen[n]["procedures"]["yk"]["mean_miscoverage"]
            - 2 * scen[n]["procedures"]["yk"]["miscoverage_se"] > ALPHA)
    ]
    ms_under = [
        n for n in names
        if (scen[n]["procedures"]["modsel"]["mean_miscoverage"]
            - 2 * scen[n]["procedures"]["modsel"]["miscoverage_se"] > ALPHA)
    ]
    yk_over = [
        n for n in names
        if scen[n]["procedures"]["yk"]["cluster_upper_95"] < ALPHA
    ]
    if yk_under:
        msg = (
            "- The naive-reuse control **undercovers** in "
            + ", ".join(f"`{n}`" for n in yk_under)
            + ": its mean miscoverage is above alpha by more than two "
            "standard errors, which is the selection bias the correction "
            "exists for. ")
        if not ms_under:
            msg += (
                "ModSel-CP is not detectably undercovering in any scenario, "
                "so the union correction removes the bias rather than "
                "relabelling it.")
        else:
            msg += (
                "ModSel-CP is also detectably undercovering in "
                + ", ".join(f"`{n}`" for n in ms_under)
                + ", so the correction is not sufficient there.")
        lines.append(msg)
    else:
        lines.append(
            "- The naive-reuse control does **not** undercover detectably in "
            "any scenario at this sample size: its mean miscoverage is within "
            "two standard errors of alpha everywhere. Selection bias is real "
            "in principle but small here.")
    if yk_over:
        lines.append(
            "- YK-baseline overcovers in " + ", ".join(
                f"`{n}`" for n in yk_over) + ", which is not a defect of the "
            "correction but a sign that its quantile is conservative on this "
            "draw.")

    better = [
        n for n in names
        if scen[n]["modsel_minus_repo"]["mean_relative_diff_ci95"][1] < 0.0
    ]
    worse = [
        n for n in names
        if scen[n]["modsel_minus_repo"]["mean_relative_diff_ci95"][0] > 0.0
    ]
    if better:
        lines.append(
            "- ModSel-CP is significantly narrower than the repository "
            "protocol in " + ", ".join(f"`{n}`" for n in better)
            + ": selecting on the calibration quantile targets the width "
            "directly, while the repository selects on a pool-side proxy.")
    if worse:
        lines.append(
            "- ModSel-CP is significantly wider than the repository protocol "
            "in " + ", ".join(f"`{n}`" for n in worse)
            + ": the union over competing candidates costs more than the "
            "selection gains.")
    if not better and not worse:
        lines.append(
            "- No scenario shows a detectable paired width difference between "
            "ModSel-CP and the repository protocol at 95%.")

    pooled = payload["pooled"]["modsel_minus_repo"]
    plo, phi = pooled["mean_relative_diff_ci95"]
    if phi < 0.0:
        lines.append(
            f"- Pooled over the scenarios, ModSel-CP is "
            f"{100 * pooled['mean_relative_diff']:+.2f}% narrower than the "
            f"repository protocol, 95% CI [{100 * plo:+.2f}%, "
            f"{100 * phi:+.2f}%].")
    elif plo > 0.0:
        lines.append(
            f"- Pooled over the scenarios, ModSel-CP is "
            f"{100 * pooled['mean_relative_diff']:+.2f}% wider than the "
            f"repository protocol, 95% CI [{100 * plo:+.2f}%, "
            f"{100 * phi:+.2f}%].")
    else:
        lines.append(
            "- Pooled over the scenarios, the ModSel-CP vs repository width "
            "difference is not distinguishable from zero at 95%.")

    rel = pooled["mean_relative_diff"]
    rlo, rhi = pooled["mean_relative_diff_ci95"]
    clears_f3 = rhi < -0.05
    lines += [
        "",
        "Against the F3 research-upgrade threshold (at least 5% lower paired "
        f"normalized width, interval excluding zero): the pooled relative "
        f"difference is {100 * rel:+.2f}% with 95% CI "
        f"[{100 * rlo:+.2f}%, {100 * rhi:+.2f}%], so the comparison "
        + ("**would clear** the 5% bar." if clears_f3 else
           "**does not clear** the 5% bar. This is a comparator result, not an "
           "F3 claim; F3 also requires validity diagnostics and an independent "
           "review."),
        "",
        "## What this does not establish",
        "",
        "- It does not change F1's acceptance decision. The repository "
        "protocol's own simultaneous bound is reported above and is unchanged "
        "by the comparison.",
        "- It does not test ModSel-CP under its own assumptions in the "
        "repository's refit-after-selection pipeline: the comparator pretrains "
        "on the pool and never refits, so it is a different protocol on the "
        "same split, not a drop-in replacement.",
        "- It does not measure sampling error over datasets beyond the 2,000 "
        "repetitions per scenario, and the paired intervals are over "
        "repetitions only.",
        "- The two selectors do not see the same amount of selection data. "
        "The repository ranks candidates on a 20% test inside the dev+select "
        "pool (12% of n), while YK and ModSel-CP select on the 20% "
        "calibration set. The measured ModSel-CP advantage therefore bundles "
        "a different selection rule with more selection data, and is an "
        "upper bound on what a pure selection-rule swap would buy.",
        "- It does not test ModSel-CP-LOO or a different candidate family; "
        "three candidates with correlated residuals is a small selection "
        "problem, which is the regime where selection bias is weakest.",
        "",
        "Per-repetition values for all three protocols are stored in the JSON, "
        "so every bound and paired difference can be recomputed from the "
        "artifact alone.",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=ACCEPTANCE_REPS)
    ap.add_argument("--scenario", nargs="*", default=list(SCENARIOS))
    ap.add_argument("--seed-base", type=int, default=20261105)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--out", default=str(CANONICAL_OUT.relative_to(ROOT)))
    ap.add_argument("--md", default=None)
    ap.add_argument("--manifest", default=None)
    ap.add_argument(
        "--render-only", action="store_true",
        help="re-render the markdown from the existing JSON; runs nothing",
    )
    args = ap.parse_args()

    if args.reps < 1:
        raise SystemExit("--reps must be positive")
    unknown = [s for s in args.scenario if s not in SCENARIOS]
    if unknown:
        raise SystemExit(f"unknown scenarios: {unknown}")

    out_path, md_path, manifest_path = resolve_outputs(
        args.out, args.md, args.manifest)

    if args.render_only:
        payload = json.loads(out_path.read_text(encoding="utf-8"))
        md_path.parent.mkdir(parents=True, exist_ok=True)
        md_path.write_text(render(payload), encoding="utf-8", newline="\n")
        print(f"re-rendered {md_path} from {out_path}")
        return

    manifest = build_manifest(
        command=(
            f"python scripts/f1_modsel_comparison.py --reps {args.reps} "
            f"--workers {args.workers}"
        ),
        datasets={"scenarios": sha256_json(
            {name: vars(SCENARIOS[name]) for name in args.scenario})},
        seeds={"seed_base": args.seed_base},
    )

    tasks = [(name, rep, args.seed_base)
             for name in args.scenario for rep in range(args.reps)]
    if args.workers > 1:
        with ProcessPoolExecutor(max_workers=args.workers) as ex:
            rows = list(ex.map(_task, tasks, chunksize=8))
    else:
        rows = [_task(t) for t in tasks]

    by_scenario: dict[str, list[dict]] = {name: [] for name in args.scenario}
    for row in rows:
        by_scenario[row["scenario"]].append(row)

    summaries = {name: summarize(by_scenario[name], args.seed_base)
                 for name in args.scenario}
    for name, s in summaries.items():
        s["mean_n_filtered"] = float(np.mean(
            [r["n_filtered"] for r in by_scenario[name]]))

    simultaneous = {
        proc: simultaneous_upper_bound(
            [np.asarray(summaries[n]["procedures"][proc]["miscoverage_per_rep"])
             for n in args.scenario],
            seed=args.seed_base,
        )
        for proc in ("repo", "yk", "modsel")
    }

    # Pooled relative difference: average the scenario means, with repetitions
    # resampled inside each scenario (scenarios are fixed strata).
    groups = [
        np.asarray([
            (r["modsel"]["mean_width"] - r["repo"]["mean_width"])
            / r["repo"]["mean_width"]
            for r in by_scenario[name]
        ], dtype=float)
        for name in args.scenario
    ]
    pooled = {
        "modsel_minus_repo": {
            "mean_relative_diff": float(np.mean([g.mean() for g in groups])),
            "mean_relative_diff_ci95": stratified_bootstrap_ci(
                groups, seed=args.seed_base),
        }
    }

    anchor = {}
    anchor_ok = None
    if ANCHOR.exists() and set(args.scenario) <= set(
            s["scenario"] for s in json.loads(
                ANCHOR.read_text(encoding="utf-8"))["scenarios"]):
        anchor = anchor_check(summaries, json.loads(
            ANCHOR.read_text(encoding="utf-8")))
        anchor_ok = anchor["ok"]

    payload = {
        "kind": "f1-modsel-comparison",
        "note": "new diagnostic experiment; not a gate change",
        "alpha": ALPHA,
        "acceptance_reps": ACCEPTANCE_REPS,
        "upper_bound_limit": UPPER_BOUND_LIMIT,
        "pilot": args.reps < ACCEPTANCE_REPS,
        "seed_base": args.seed_base,
        "reps": args.reps,
        "workers": args.workers,
        "simultaneous": simultaneous,
        "anchor": anchor,
        "anchor_ok": anchor_ok,
        "pooled": pooled,
        "scenarios": summaries,
        "protocols": {
            "repo": "select on dev+select, refit on pool, split conformal on "
                    "calibration (committed F1 protocol)",
            "yk": "pretrain on dev+select, select and calibrate on the same "
                  "calibration rows, no correction",
            "modsel": "pretrain on dev+select, ModSel-CP residual-score union "
                      "on calibration",
        },
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps(payload, indent=1, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n")

    text = render(payload)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(text, encoding="utf-8", newline="\n")

    manifest["outputs"] = {
        "results": display_path(out_path),
        "markdown": display_path(md_path),
        "pilot": payload["pilot"],
        "anchor_ok": anchor_ok,
    }
    write_manifest(manifest_path, manifest)

    print(text)
    print(f"\nwrote {out_path}\nwrote {md_path}\nwrote {manifest_path}")
    if anchor_ok is False:
        raise SystemExit(
            "anchor check failed: the replayed repository protocol does not "
            "match selection/repetitions.json")


if __name__ == "__main__":
    main()
