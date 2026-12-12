"""CLI: fetch once, analyze offline, then explore the dashboard."""
from __future__ import annotations

import argparse
import html
import json
from pathlib import Path
import numpy as np
import pandas as pd

from .analysis import (effect_statistic, eligible_mask, game_bootstrap,
    location_probabilities, null_summary, prior_streaks, simulate, streak_table)
from .data import ROOT, fetch_data, load_shots, validate_shots
from .charts import calibration_chart, shot_chart, simulation_chart, streak_chart
from .seasons import CURRY, SEASONS


def analyze(repetitions=10000, seed=30, case=CURRY):
    df = load_shots(case)
    threshold = 2
    observed = effect_statistic(df.made, df.game_id, threshold)
    probabilities, model_metrics, calibration = location_probabilities(df)
    constant = simulate(np.full(len(df), df.made.mean()), df.game_id, repetitions, seed, threshold)
    adjusted = simulate(probabilities, df.game_id, repetitions, seed, threshold)
    hot = (prior_streaks(df.made, df.game_id) >= threshold) & eligible_mask(df.game_id)
    other = eligible_mask(df.game_id) & ~hot
    table = streak_table(df)
    result = {"case": case.key, "player": case.player, "season": case.season, "season_type": "Regular Season",
        "selection_note": case.selection_note, "context_url": case.context_url,
        "threshold": threshold, "seed": seed, "repetitions": repetitions,
        "validation": validate_shots(df, case=case), "observed_effect": observed,
        "hot": {"attempts": int(hot.sum()), "makes": int(df.loc[hot, "made"].sum()), "fg_pct": float(df.loc[hot, "made"].mean())},
        "other": {"attempts": int(other.sum()), "makes": int(df.loc[other, "made"].sum()), "fg_pct": float(df.loc[other, "made"].mean())},
        "bootstrap": game_bootstrap(df, seed=seed + 1),
        "constant_null": null_summary(constant, observed),
        "location_null": null_summary(adjusted, observed), "model": model_metrics}
    report_dir = case.report_dir
    report_dir.mkdir(parents=True, exist_ok=True)
    result["provenance"] = json.loads(case.provenance_path.read_text(encoding="utf-8"))
    (report_dir / "results.json").write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
    table.to_csv(report_dir / "streak_summary.csv", index=False)
    calibration.to_csv(report_dir / "calibration.csv", index=False)
    pd.DataFrame({"constant": constant, "location": adjusted}).to_csv(report_dir / "simulations.csv", index=False)
    df.assign(prior_makes=prior_streaks(df.made, df.game_id),
        eligible=eligible_mask(df.game_id), location_probability=probabilities).to_csv(
            case.analysis_path, index=False)
    write_report(df, result, table, constant, adjusted, calibration, report_dir)
    write_preview(result, table, adjusted, report_dir)
    return result


def write_report(df, result, table, constant, adjusted, calibration, report_dir):
    r = result
    ci = r["bootstrap"]["interval_95"]
    charts = [streak_chart(table), simulation_chart(constant, r["observed_effect"], "Chance baseline · constant shooting ability"),
        simulation_chart(adjusted, r["observed_effect"], "Location-adjusted baseline"), shot_chart(df), calibration_chart(calibration)]
    chart_html = "".join(f'<section>{fig.to_html(full_html=False, include_plotlyjs=True if i == 0 else False)}</section>' for i, fig in enumerate(charts))
    conclusion = ("The observed uplift exceeds the upper tail of this model's simulations." if r["location_null"]["p_upper"] < .05
        else "This analysis does not provide strong evidence of positive hot-hand shooting under the location-adjusted model.")
    content = f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(r['player'])} · The Hot Hand Investigation</title><style>
body{{margin:0;background:#f8f7f3;color:#17243b;font:17px/1.6 system-ui,sans-serif}}main{{max-width:1100px;margin:auto;padding:55px 25px}}
h1{{font-size:clamp(36px,6vw,70px);line-height:1.05;letter-spacing:-2px;max-width:850px}}.eyebrow{{letter-spacing:3px;font-size:12px;font-weight:700;color:#956b17}}
.lede{{font-size:22px;max-width:800px}}.metrics{{display:flex;gap:25px;flex-wrap:wrap;border-block:1px solid #d8dad4;padding:22px 0;margin:30px 0}}
.metric{{flex:1;min-width:160px}}.metric strong{{display:block;font-size:34px}}section{{margin:28px 0;padding:14px;border:1px solid #e2e3dc;border-radius:12px}}
.note{{padding:24px;background:#eeeee7;border-radius:10px}}a{{color:#227d83}}footer{{font-size:13px;margin-top:40px}}code{{font-size:14px}}
</style></head><body><main><div class="eyebrow">COURTSIDE LAB · {html.escape(r['player'].upper())} · {r['season']}</div>
<h1>What happens<br>after two makes?</h1><p class="lede">A season of shots. {r['repetitions']:,} simulated seasons per model. One question about the hot hand.</p>
<p>{html.escape(r['selection_note'])} <a href="{html.escape(r['context_url'])}">Selection context</a>.</p>
<div class="metrics"><div class="metric">Field-goal attempts<strong>{r['validation']['attempts']:,}</strong></div><div class="metric">After 2+ makes<strong>{r['hot']['fg_pct']:.1%}</strong></div>
<div class="metric">Other eligible shots<strong>{r['other']['fg_pct']:.1%}</strong></div><div class="metric">Observed difference<strong>{r['observed_effect']*100:+.1f} pp</strong></div></div>
<p class="note"><strong>{html.escape(conclusion)}</strong><br>Game-bootstrap 95% interval for the observed difference: {ci[0]*100:+.1f} to {ci[1]*100:+.1f} percentage points.
Location-adjusted upper-tail Monte Carlo p ≈ {r['location_null']['p_upper']:.3f}. This is a model-dependent comparison, not a causal claim.</p>
{chart_html}<h2>How to read the experiment</h2><p>Shots are ordered within each game. The first attempt is excluded from the effect comparison.
The primary statistic is FG% after at least two consecutive makes minus FG% on other eligible attempts. Streaks cross quarters, but never games; free throws do not count.
Each simulation rebuilds its own streaks. The histogram's central 95% interval describes the null simulations, not a confidence interval for the real effect.</p>
<p>The location model uses distance and court zone in regularized logistic regression. Five-fold cross-validation holds out whole games.
Its held-out Brier score is {r['model']['brier_location']:.4f}, versus {r['model']['brier_baseline']:.4f} for a training-fold FG% baseline; lower is better.</p>
<p>Probabilities are estimated and held fixed during simulation. Their estimation uncertainty is not included in the Monte Carlo p-value.
Defense, fatigue, shot selection, and game context remain possible explanations. The model is retrospective, not a future-game forecast.
One player-season cannot settle the existence of the hot hand. Player-season comparisons are exploratory; reported p-values are not corrected for testing multiple seasons or thresholds.</p>
<footer>Data: <a href="https://github.com/DomSamangy/NBA_Shots_04_25">NBA shot archive (NBA.com source)</a>.
Validated against <a href="{html.escape(r['provenance']['totals_reference'])}">published season totals</a>.
Source hashes and validation are in results.json. Random seed: {r['seed']}. This report works offline.</footer></main></body></html>'''
    (report_dir / "report.html").write_text(content, encoding="utf-8")


def write_preview(r, table, adjusted, report_dir):
    import os
    import tempfile
    os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "nba-hothand-matplotlib"))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11})
    fig, axes = plt.subplots(1, 2, figsize=(13, 6), facecolor="#F8F7F3")
    fig.suptitle(f"{r['player'].upper()} / HOT HAND", x=.07, ha="left", fontsize=22, fontweight="bold", color="#17243B")
    fig.text(.07, .86, f"{r['season']} regular season  ·  {r['validation']['attempts']:,} attempts  ·  {r['repetitions']:,} simulated seasons per model", color="#526074")
    for ax in axes:
        ax.set_facecolor("#F8F7F3")
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].bar(table.prior_makes, table.fg_pct*100, color=["#17243B", "#17243B", "#C99326", "#C99326"])
    for i, row in table.iterrows():
        axes[0].text(i, row.fg_pct*100+2, f"{row.fg_pct:.1%}\nn={row.attempts}", ha="center", fontsize=10)
    axes[0].set(ylim=(0, 65), xlabel="Consecutive makes before attempt", ylabel="Field-goal percentage", title="Observed shooting")
    axes[1].hist(adjusted*100, bins=45, color="#227D83", alpha=.85)
    axes[1].axvline(r["observed_effect"]*100, color="#C99326", linewidth=3, label=f"Observed: {r['observed_effect']*100:+.1f} pp")
    axes[1].set(xlabel="After-streak minus other FG% (percentage points)", ylabel="Simulated seasons", title="Location-adjusted independent-shot model")
    axes[1].legend(frameon=False)
    fig.text(.07, .035, "Streaks reset each game. First attempts excluded. Simulation results depend on the model; they do not establish causation.", fontsize=9, color="#526074")
    fig.subplots_adjust(left=.07, right=.97, top=.73, bottom=.18, wspace=.28)
    fig.savefig(report_dir / "preview.png", dpi=160, facecolor=fig.get_facecolor())
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    fetch = commands.add_parser("fetch", help="Fetch and validate a player-season's shot history")
    fetch.add_argument("--case", choices=SEASONS, default=CURRY.key)
    fetch.add_argument("--source", choices=["archive", "nba"], default="archive")
    fetch.add_argument("--archive-path", type=Path, help="Use an existing archive ZIP")
    run = commands.add_parser("analyze", help="Run the reproducible offline analysis")
    run.add_argument("--case", choices=SEASONS, default=CURRY.key)
    run.add_argument("--simulations", type=int, default=10000)
    run.add_argument("--seed", type=int, default=30)
    args = parser.parse_args()
    case = SEASONS[args.case]
    if args.command == "fetch":
        print(json.dumps(fetch_data(args.source, args.archive_path, case), indent=2))
    else:
        if args.simulations < 100:
            parser.error("Use at least 100 simulations; 10000 is recommended")
        result = analyze(args.simulations, args.seed, case)
        print(json.dumps({key: result[key] for key in ["observed_effect", "hot", "other", "constant_null", "location_null", "model"]}, indent=2))
        print(f"Wrote {case.report_dir / 'report.html'} and preview.png")


if __name__ == "__main__":
    main()
