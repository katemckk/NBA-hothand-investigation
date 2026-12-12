# NBA Hot-Hand Investigation

**After a player makes two consecutive field goals, is the next shot more likely to go in than an independent-shot model would predict?**

This project investigates that question using **Stephen Curry's 2023–24 season** and **Klay Thompson's 2016–17 season**, with reproducible simulations, a shot-location model, and an interactive dashboard. More player analyses are in progress!

## What is the hot hand?

A shooter hits a jumper, comes down the floor, and hits another. The crowd gets louder. Teammates look for them. The next attempt feels more likely to fall.

That is the intuition behind the **hot hand**: a player can enter a temporary state of elevated shooting ability, with recent makes signaling a higher chance of making the next shot. Fans might describe it as confidence, rhythm, or being “in the zone.” Those are possible explanations; a streak alone does not identify the mechanism. The belief that recent success predicts more success is the central question in the [original hot-hand study](https://www.landsburg.org/hothand.pdf).

There are two different claims to separate. **Predictability** asks whether recent makes tell us something about the next shot, beyond what we know about the shooter and shot difficulty. **Causation** asks whether making those earlier shots actually improves the player's ability. This project tests a form of predictability; it cannot establish causation.

## Why basketball fans believe it

Some performances make the intuition hard to shake:

- **Michael Jordan (1992):** six first-half threes in Finals Game 1, followed by his famous shrug. [NBA retrospective](https://www.nba.com/news/history-top-moments-michael-jordan-shrug-1992).
- **Tracy McGrady (2004):** 13 points in the final 35 seconds against San Antonio. [NBA retrospective](https://www.nba.com/watch/video/channels/nba_tv/2013/08/26/tracy-mcgrady-13-points-in-35-seconds.nba?plsrc=nba).
- **Klay Thompson (2015):** a 37-point quarter against Sacramento, shooting 13-for-13 from the field. [Warriors retrospective](https://www.nba.com/warriors/news-blogs/tdiwh-klay37).

These are compelling reasons to investigate. They also illustrate the statistical challenge: we notice an extraordinary run after it happens, among many games and opportunities for a streak. Even independent shots produce clusters of makes. A highlight tells us that something remarkable occurred; deciding whether a player's underlying probability changed requires a comparison with what chance would produce.

The moments above provide context, rather than additional datasets analyzed here. This repository's two case studies are the Curry and Thompson seasons listed at the top.

## What has the research found?

The research has changed both the answer and the way the question should be tested. These are selected milestones, not an exhaustive review.

| Study | Approach and finding | Why it matters here |
| --- | --- | --- |
| **Gilovich, Vallone & Tversky (1985)** — [*The Hot Hand in Basketball: On the Misperception of Random Sequences*](https://www.landsburg.org/hothand.pdf) | Examined 76ers field goals, Celtics free throws, and a controlled Cornell shooting experiment. Their analyses found no evidence that successive successes predicted improved shooting, despite players' and fans' beliefs. They argued that people perceive more structure in random sequences than is warranted. | This is the influential **hot-hand fallacy** argument: seeing a streak is not enough to establish dependence. Their finding concerned the data and tests they used; it was not a universal proof that temporary changes in ability cannot occur. |
| **Bocskocsky, Ezekowitz & Stein (2014)** — [*Heat Check: New Evidence on the Hot Hand in Basketball*](https://carolynstein.github.io/files/papers/hot_hand.pdf), working paper | Used more than 83,000 shots from the 2012–13 NBA season with optical tracking. Players who had recently outperformed expectations took harder shots and faced tighter defense. After accounting for shot difficulty, the authors found evidence of improved next-shot success. | A player's raw FG% can hide an improvement if their next attempts become harder. This motivates our location adjustment, although our distance-and-zone model lacks the study's defensive tracking information. |
| **Miller & Sanjurjo (2018)** — [*Surprised by the Hot Hand Fallacy? A Truth in the Law of Small Numbers*](https://ditraglia.com/erm/Miller-Sanjurjo-2018.pdf) | Identified a finite-sample **streak-selection bias**: a commonly used after-success shooting-rate estimator is biased downward even for independent outcomes. Correcting this bias reversed the original conclusion for the controlled shooting data they reanalyzed. | The null expectation for a streak-based statistic cannot simply be assumed. We rebuild streaks and calculate the same statistic in every simulated season, capturing selection effects under each specified model. |
| **Ritzwoller & Romano (2021 revision)** — [*Uncertainty in the Hot Hand Fallacy: Detecting Streaky Alternatives to Random Bernoulli Sequences*](https://arxiv.org/abs/1908.01406v6), preprint | Studied permutation tests and statistical power in controlled shooting experiments. They found that substantially larger samples were needed for informative measurements. In one experiment with available data, evidence surviving multiple-testing adjustments was concentrated in one shooter. | Detecting an effect in some shooters does not make it universal, and failing to detect one does not establish its absence. Sample size, uncertainty, and the number of comparisons matter. |

The evidence supports a more careful question: **for which players, in which settings, and under which definition does recent shooting success predict future success?** These studies examine different settings and measures, so their findings should not be treated as interchangeable estimates of one universal effect. The later work challenges a blanket dismissal of the hot hand while leaving room for fans to overestimate how often it occurs or how large it is.

## How this project approaches the question

We define a streak before looking at its result: **at least two consecutive made field goals within the same game**. We then compare next-shot FG% after those streaks with FG% on other eligible attempts, excluding the first attempt of each game.

The comparison runs against **10,000 simulated seasons per baseline**: one gives every shot the player's season FG%, and the other uses probabilities estimated from distance and court zone. Both preserve game boundaries and rebuild streaks from their own simulated outcomes. Whole-game bootstrapping provides a separate interval for uncertainty in the observed difference.

This is a focused, explainable investigation of two player-seasons. It can show whether their observed patterns are unusual under these models. It cannot settle the entire hot-hand debate, measure every source of shot difficulty, or demonstrate that one made shot causes the next. The findings below include the inconclusive results as well as the observed increases.

![Klay Thompson's observed streak shooting and location-adjusted simulation](reports/klay-2016-17/preview.png)

## What the analysis found

| Player / season | After 2+ makes | Other eligible shots | Difference | Location-adjusted p |
| --- | --- | --- | --- | --- |
| Curry 2023–24 | 46.5% (120/258) | 44.8% (499/1,113) | +1.68 pp | 0.299 |
| Thompson 2016–17 | 49.1% (137/279) | 46.7% (476/1,019) | +2.39 pp | 0.254 |

Neither increase was unusually large under its location-adjusted independent-shot model. These exploratory comparisons do not prove the absence of a hot hand. P-values are not corrected for examining multiple players or thresholds.

Klay's season was chosen for his [60-point game on December 5, 2016](https://www.nba.com/warriors/closer-look-klay-goes-60), before running its analysis. That selection rationale is recorded in the results. We did not search player-seasons until a significant result appeared.

The original Curry result in more detail:

| Measure | Result |
| --- | --- |
| After 2+ consecutive makes | 120 / 258 = **46.5%** |
| Other eligible attempts | 499 / 1,113 = **44.8%** |
| Observed difference | **+1.68 percentage points** |
| 95% whole-game bootstrap interval | **−4.87 to +7.70 percentage points** |
| Location-adjusted upper-tail Monte Carlo p | **0.299** |
| Held-out location-model Brier score | **0.2427**, versus **0.2476** for the baseline |

The observed increase was not unusually large under either independent-shot model. This player-season does not provide strong evidence of positive hot-hand shooting under these assumptions; the uncertainty is too broad to rule an effect out. These are model-dependent associations, not causal conclusions.

## Start here

Open the **[Klay report](reports/klay-2016-17/report.html)** or **[Curry report](reports/report.html)** in a browser to see the completed analysis without installing anything. Download the HTML file first if viewing this repository on GitHub. Each report embeds Plotly and does not require a network connection.

For the code, read these files in order:

1. `src/hot_hand/seasons.py` and `data.py` — the player-season configurations, data sources, and validation.
2. `src/hot_hand/analysis.py` — streaks, the effect statistic, simulations, and the location model.
3. `src/hot_hand/cli.py` — how the experiment and report fit together.
4. `app.py` — the interactive presentation.

## Run locally

Python 3.11+ is required. Download or clone the repository, then open a terminal in the `NBA-hothand-investigation` folder:

```bash
python -m venv .venv
```

Activate it on Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Or on macOS/Linux:

```bash
source .venv/bin/activate
```

Then:

```bash
python -m pip install -e ".[dev]"
hot-hand fetch --case curry-2023-24 --source archive
hot-hand analyze --case curry-2023-24 --simulations 10000 --seed 30
hot-hand fetch --case klay-2016-17 --source archive
hot-hand analyze --case klay-2016-17 --simulations 10000 --seed 30
python -m pytest -q
python -m streamlit run app.py
```

The first run downloads the source archives and builds each player's local shot data. Later runs only need `python -m streamlit run app.py`. Open the local URL printed in the terminal; press Ctrl+C to stop the server.

Omitting `--case` defaults to Curry. In the dashboard, use **Player & season** to switch; **Compare seasons** shows the fixed 2+ comparison. Completed reports for both seasons are included in this repository and can be read before downloading any data.

If PowerShell blocks activation, call `.venv\Scripts\python.exe` and `.venv\Scripts\hot-hand.exe` directly instead.

`requirements-lock.txt` records the exact environment used for the included results (Windows / Python 3.14). On that platform, install it before `pip install -e ".[dev]"` to reproduce those package versions. The version ranges in `pyproject.toml` are preferable on other Python versions.

## Data and validation

Default: [DomSamangy's NBA shot archive](https://github.com/DomSamangy/NBA_Shots_04_25), which identifies NBA.com as its source. Downloads are pinned to a repository commit. Only the configured player's rows are retained. Each case has its own processed data, provenance, and reports, so running one never overwrites the other.

Validation checks:

- 1,445 attempts, 650 makes, 74 games, 876 three-point attempts, 357 three-point makes, matching [published season totals](https://www.basketball-reference.com/players/c/curryst01.html).
- Klay: 1,376 attempts, 644 makes, 78 games, 647 three-point attempts, 268 three-point makes, matching [his published season totals](https://www.basketball-reference.com/players/t/thompkl01.html).
- Correct player, season dates, valid clocks and outcomes, finite coordinates, and no duplicate rows.
- No ambiguous ordering: both player-seasons have **zero tied game clocks**. Any future tied clocks without event IDs cause an error rather than an invented order.
- Game IDs retain their leading zeros. Shots are sorted by date, game, period, and descending clock.

The archive's coordinates are already in feet, with the hoop at `(0, 5.25)`. The optional NBA importer converts native coordinates to that convention. The source's plotting code supports this convention; its README's generic coordinate-range description is not sufficient on its own.

Optional direct NBA import:

```bash
python -m pip install -e ".[nba]"
hot-hand fetch --source nba
hot-hand analyze
```

This uses `ShotChartDetail`, the configured player and season, regular season, and `FGA` (makes **and** misses). Add `--case klay-2016-17` for Thompson. NBA requests can time out or be blocked on hosted networks. The dashboard does not make API requests. The direct importer is provided as an alternative; the included analyses use the archive.

Downloaded data are excluded from Git. The source repository does not display a data license; this project does not grant a license to NBA data. Fetch scripts and derived results make the work reproducible without committing the full source archive. Raw downloads and processed shot tables are created locally by the commands above.

## The experiment

**Primary definition:** a shot is “after a streak” if the selected player made at least two consecutive field goals immediately before it in the same game.

```text
Outcome:       make  make  miss  make  make  make
Prior streak:     0     1     2     0     1     2
After 2+?:      no    no   yes    no    no   yes
```

The current outcome never enters its own streak label. Streaks carry across quarters and reset between games. Free throws do not count or break the field-goal streak. A game's first attempt is excluded from the comparison, even though its bookkeeping streak is zero.

The effect is:

**FG% after 2+ makes − FG% on other eligible attempts**

Results are reported in **percentage points**, not relative percent changes. The study uses all field goals; the dashboard deliberately does not filter to threes and silently redefine the shot sequence.

### Two independent-shot baselines

1. **Constant ability:** each attempt has the selected player's observed season FG% as its make probability. Preserve game boundaries and attempt counts; generate new outcomes.
2. **Location-adjusted:** regularized logistic regression estimates make probability from distance and court zone. Five-fold `GroupKFold` holds out whole games. Each attempt's prediction comes from a model that did not train on its game. Simulate independent outcomes using those predictions and actual shot locations.

Both baselines rebuild streaks from each simulation's outcomes and calculate the exact same statistic. Never reuse real streak labels on simulated shots. This accounts for streak-selection effects under each specified null; it does not eliminate all model misspecification. See [Miller and Sanjurjo (2018)](https://ditraglia.com/erm/Miller-Sanjurjo-2018.pdf) for why selection matters.

The one-sided Monte Carlo p-value is `(1 + simulations at least as high as observed) / (1 + valid simulations)`. It addresses a **positive** hot-hand alternative. Undefined simulations are excluded and counted explicitly. The default seed is 30 and each baseline has 10,000 simulations.

### Two different intervals

- **Null interval:** the central 95% of simulated effects, describing what the specified independent-shot model produces.
- **Effect interval:** a 95% percentile bootstrap interval obtained by resampling whole games with replacement, 2,000 times (74 games per draw for Curry, 78 for Klay). This preserves dependence within a game and the shot-weighted statistic; it assumes games are suitable resampling units.

These are not interchangeable. Neither is a causal effect estimate.

### Model checks and limits

Held-out Brier score and log loss are compared with a training-fold FG% baseline. A five-bin calibration chart compares predicted and actual make rates. Lower probability-prediction errors are better; good calibration does not prove the model captures every confounder.

This is retrospective cross-validation, not a forecast: training folds may include games later in the season. Estimated probabilities are held fixed in simulations, so p-values do **not** incorporate parameter-estimation uncertainty. Distance and zone do not capture defender pressure, fatigue, shot-clock pressure, or all aspects of shot selection. Holding actual locations fixed also conditions on shot selection that might itself respond to a streak.

One player-season has limited power. Failure to find a positive effect is not evidence that no effect exists. Thresholds 1+, 3+, and 4+ in the dashboard are exploratory; selecting whichever looks most significant would require accounting for multiple testing.

## Project layout

```text
app.py                    Streamlit dashboard
src/hot_hand/
  seasons.py              Player-season settings and isolated paths
  data.py                 Download, normalize, validate, order
  analysis.py             Statistical functions
  charts.py               Shared interactive charts
  cli.py                  Experiment and report generation
tests/                    Synthetic-data tests and dashboard smoke test
reports/
  report.html             Standalone interactive report
  preview.png             README figure
  results.json            Effects, uncertainty, model checks, provenance
  simulations.csv         Both simulated effect distributions
  streak_summary.csv      Counts and shooting percentages
  calibration.csv         Held-out calibration bins
  klay-2016-17/            The same report artifacts for Klay
data/                     Local downloads and processed shots (gitignored)
docs/                     Explanation guide and extension ideas
```

GitHub Actions runs the synthetic-data tests without NBA access. The dashboard smoke test runs when both local player-season analyses exist and is skipped in a clean CI checkout. Regression tests validate both players' report counts and simulation p-values when report artifacts are present.

