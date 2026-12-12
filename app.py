"""Run from the repository root: python -m streamlit run app.py"""
import json
import numpy as np
import pandas as pd
import streamlit as st

from hot_hand.analysis import effect_statistic, eligible_mask, null_summary, prior_streaks, simulate, streak_table
from hot_hand.charts import calibration_chart, shot_chart, simulation_chart, streak_chart
from hot_hand.data import ROOT
from hot_hand.seasons import CURRY, KLAY, SEASONS

st.set_page_config(page_title="NBA | The Hot Hand", page_icon="🏀", layout="wide")
with st.sidebar:
    selected = st.selectbox("Player & season", [KLAY.key, CURRY.key],
        format_func=lambda key: SEASONS[key].label, key="player_season")
case = SEASONS[selected]
st.caption(f"COURTSIDE LAB     ·     {case.player.upper()}     ·     {case.season} REGULAR SEASON")
st.title("What happens after two makes?")
st.markdown("Explore a season of shots—and the seasons that could have happened by chance.")

paths = [case.report_dir / "results.json", case.analysis_path, case.report_dir / "simulations.csv"]
if not all(path.exists() for path in paths):
    st.info(f"Build this season first: `hot-hand fetch --case {case.key}` then `hot-hand analyze --case {case.key}`.")
    st.stop()
results = json.loads(paths[0].read_text(encoding="utf-8"))
df = pd.read_csv(paths[1], dtype={"game_id": str})
sims = pd.read_csv(paths[2])
st.caption(case.selection_note)

with st.sidebar:
    st.header("The experiment")
    st.write(f"{case.player} · {results['validation']['games']} games · {results['validation']['attempts']:,} attempts")
    threshold = st.selectbox("Consecutive makes before a shot", [2, 1, 3, 4], format_func=lambda x: f"{x}+ makes", key="threshold")
    baseline = st.radio("Independent-shot baseline", ["Location-adjusted", "Constant FG%"])
    st.caption("2+ makes is the primary analysis. Comparing players or thresholds is exploratory; p-values are unadjusted for multiple comparisons.")
    st.divider()
    st.caption("All data and computations are local. No live NBA requests are made by this dashboard.")

@st.cache_data(show_spinner="Simulating independent-shot seasons…")
def exploratory(probabilities, games, threshold, repetitions, seed):
    return simulate(probabilities, games, repetitions, seed, threshold)

observed = effect_statistic(df.made, df.game_id, threshold)
hot = (prior_streaks(df.made, df.game_id) >= threshold) & eligible_mask(df.game_id)
other = eligible_mask(df.game_id) & ~hot
if threshold == 2:
    values = sims["location" if baseline == "Location-adjusted" else "constant"].to_numpy()
else:
    probs = df.location_probability.to_numpy() if baseline == "Location-adjusted" else np.full(len(df), df.made.mean())
    values = exploratory(probs, df.game_id.to_numpy(), threshold, results["repetitions"], results["seed"])
summary = null_summary(values, observed)
columns = st.columns(4)
columns[0].metric(f"After {threshold}+ makes", f"{df.loc[hot, 'made'].mean():.1%}")
columns[1].metric("Other eligible shots", f"{df.loc[other, 'made'].mean():.1%}")
columns[2].metric("Observed difference", f"{observed*100:+.1f} pp")
columns[3].metric("Upper-tail Monte Carlo p", f"{summary['p_upper']:.3f}")
st.caption(f"{int(hot.sum())} after-streak attempts · {int(other.sum())} other eligible attempts · first shot of each game excluded")
if summary["p_upper"] >= .05:
    st.info("The observed difference is not unusually high under this baseline. This does not establish that a hot-hand effect is absent.")
else:
    st.info("The observed difference is unusually high under this baseline. Model assumptions and unmeasured context still matter.")

overview, location, method, comparison = st.tabs(["The experiment", "Shot locations", "Method & model checks", "Compare seasons"])
with overview:
    left, right = st.columns([1, 1.2])
    left.plotly_chart(streak_chart(streak_table(df)), width="stretch")
    right.plotly_chart(simulation_chart(values, observed, baseline + " simulations"), width="stretch")
    low, high = summary["interval_95"]
    st.write(f"The middle 95% of simulated differences fall between **{low*100:+.1f} and {high*100:+.1f} percentage points**. This is a null-model interval, not an effect confidence interval.")
    if threshold == 2:
        low, high = results["bootstrap"]["interval_95"]
        st.write(f"Resampling whole games gives a 95% bootstrap interval of **{low*100:+.1f} to {high*100:+.1f} percentage points** for the observed difference.")
with location:
    view = st.radio("Show attempts", ["All shots", "After selected streak", "Other eligible shots"], horizontal=True)
    subset = df if view == "All shots" else df.loc[hot if view == "After selected streak" else other]
    st.plotly_chart(shot_chart(subset), width="stretch")
    st.caption(f"{len(subset)} attempts shown. Full shot extent is retained, including long heaves. This filter changes only the map.")
with method:
    st.markdown("""**Primary question:** Is FG% after 2+ consecutive makes higher than on other eligible attempts?

    1. Order attempts within games; carry streaks across quarters, reset between games.
    2. Exclude game-opening attempts. Free throws do not enter the sequence.
    3. Generate independent outcomes using either season FG% or location-based probabilities.
    4. Rebuild streaks inside every simulation and compute the same difference.
    5. Compare the real result with the simulated distribution.

    **Location model:** regularized logistic regression using distance and court zone. Five folds hold out entire games; held-out probabilities feed the simulation. This is retrospective analysis, not a forecasting test.
    """)
    st.plotly_chart(calibration_chart(pd.read_csv(case.report_dir / "calibration.csv")), width="stretch")
    st.json(results["model"])
    st.caption("Brier score and log loss measure probability prediction error; lower is better. The comparison baseline uses training-fold FG%.")
    st.warning("The model omits defense, fatigue and other context. Estimated probabilities are held fixed in simulations; p-values do not include their estimation uncertainty. One player-season cannot establish causation or settle the hot-hand debate.")
    st.markdown("[Data source](https://github.com/DomSamangy/NBA_Shots_04_25) · [Method background](https://ditraglia.com/erm/Miller-Sanjurjo-2018.pdf)")
    st.json(results["provenance"])
with comparison:
    rows = []
    for season_case in SEASONS.values():
        result_path = season_case.report_dir / "results.json"
        if result_path.exists():
            item = json.loads(result_path.read_text(encoding="utf-8"))
            rows.append({"Player / season": season_case.label,
                "After 2+ makes": f"{item['hot']['fg_pct']:.1%}",
                "Other eligible shots": f"{item['other']['fg_pct']:.1%}",
                "Difference (pp)": round(item["observed_effect"] * 100, 2),
                "Location-adjusted p": round(item["location_null"]["p_upper"], 3)})
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    st.caption("Fixed 2+ threshold for this comparison, regardless of the sidebar setting. These are exploratory, unadjusted comparisons; a bigger observed difference does not establish a stronger underlying hot hand.")
st.download_button("Download analysis summary", json.dumps(results, indent=2), f"{case.key}_results.json", "application/json")
