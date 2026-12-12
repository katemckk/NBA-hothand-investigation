# Explain the project in an interview

## A 30-second description

“I investigated whether Stephen Curry shot better after making consecutive field goals in 2023–24. I validated and ordered his shot data, measured next-shot shooting after streaks, and compared it with 10,000 simulated seasons. I then gave each attempt a location-based probability using a simple model trained on other games. The project makes its assumptions explicit and includes tests, a reproducible pipeline, and an interactive dashboard.”

Add the actual result from `reports/results.json`; do not claim that the project proves or disproves the hot hand. The follow-up study uses Klay Thompson's 2016–17 season, with results in `reports/klay-2016-17/results.json`. Both cases run through the same functions and retain separate files.

## Questions you should be comfortable answering

**Why simulate?** Random sequences produce streaks. Simulation gives a concrete distribution of the same statistic under a specified no-dependence model.

**Why not compare after-streak FG% directly with season FG%?** The selected attempts and the full season are different samples. Applying the identical statistic and streak-selection rule to simulations provides a relevant reference distribution, including its selection behavior.

**Why recompute streaks?** A simulated miss breaks a simulated streak, even if Curry actually made that shot. Keeping the real labels would test a different question.

**Why logistic regression?** It maps distance and zone to probabilities between zero and one. Its predictors and assumptions are easy to inspect. Regularization shrinks unstable coefficients, especially in sparse zones.

**Why hold out games?** Shots within a game share context. Splitting whole games prevents outcomes from the same game training its own predicted probabilities. It is still a retrospective analysis.

**What is the Brier score?** The average squared difference between a predicted probability and the binary outcome. A confident incorrect prediction gets a larger penalty.

**What does p = 0.2 mean?** Roughly 20% of simulations under this fitted model produced a statistic at least as high as observed. It is not a 20% probability that the null hypothesis is true.

**What does the bootstrap do?** Resamples complete games and recalculates the shot-weighted effect. It estimates sampling variability while preserving the observed sequence within each selected game.

**What would you improve?** Add shot-clock and defender context, compare alternative probability models, quantify model-estimation uncertainty, examine elapsed time between attempts, and replicate across seasons. Define hypotheses before searching across players and thresholds.

**Why Klay's 2016–17 season?** His famous 60-point game motivated an exploratory follow-up. We chose the season before calculating its streak result. An exceptional scoring night and a season-wide association between consecutive shot outcomes are different questions. Neither tested season produced strong evidence under this model, and we report both instead of searching until one looks significant.

## Suggested learning order

1. Hand-label a six-shot sequence and verify `prior_streaks`.
2. Calculate the effect with pencil and paper.
3. Run 100 constant-probability simulations, then 10,000.
4. Explain why the null histogram need not be centered exactly at zero.
5. Inspect the location model's calibration and probability errors.
6. Trace one dashboard value back to its function and input rows.
