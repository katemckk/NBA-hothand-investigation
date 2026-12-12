# Validation record

The included analyses were generated on Windows with Python 3.14. Exact dependency versions are in `requirements-lock.txt`. Source URLs, retrieval timestamps, and data hashes are recorded in each report's `results.json`.

## Data checks

| Case | Attempts | Makes | Games | Three-point attempts | Three-point makes |
| --- | --- | --- | --- | --- | --- |
| Curry 2023–24 | 1,445 | 650 | 74 | 876 | 357 |
| Thompson 2016–17 | 1,376 | 644 | 78 | 647 | 268 |

Both player-seasons match their published totals. Neither contains tied shot clocks, duplicate rows, or missing required values. Player, date, clock, and coordinate checks run before analysis.

## Statistical and interface checks

- The simulated statistics match an independent, slower reference calculation on synthetic sequences.
- Streak labels use only preceding outcomes and reset between games.
- Held-out game outcomes do not affect that game's predicted probabilities.
- Report regression checks verify both players' counts and Monte Carlo p-values.
- Rerunning Curry through the multi-player pipeline reproduced the original numerical results.
- With both local datasets present, all **21 tests** passed. Streamlit's AppTest exercised switching players, streak thresholds, baselines, and shot-map filters.
- In the clean upload package, **20 tests passed and 1 was skipped**. The dashboard interaction test requires both player-seasons to be fetched and analyzed first.
- Preview figures were visually inspected. Full browser rendering was not visually verified.

The optional direct NBA importer was not tested against the live NBA service. The included analyses use the pinned archive source.
