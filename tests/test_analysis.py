import numpy as np
import pandas as pd
import pytest

from hot_hand.analysis import (effect_statistic, eligible_mask, game_bootstrap,
    location_probabilities, null_summary, prior_streaks, simulate)


def test_streaks_use_only_prior_outcomes_and_reset_games():
    made = [1, 1, 0, 1, 1, 1, 1, 0]
    games = ["a"] * 6 + ["b"] * 2
    assert prior_streaks(made, games).tolist() == [0, 1, 2, 0, 1, 2, 0, 1]
    assert eligible_mask(games).tolist() == [False, True, True, True, True, True, False, True]


def test_hand_computed_effect():
    # After 2+: [miss, make] -> 50%; other eligible: three makes -> 100%.
    assert effect_statistic([1, 1, 0, 1, 1, 1], ["a"] * 6) == -.5


def test_undefined_effect_is_not_zero():
    assert np.isnan(effect_statistic([0, 0, 0], ["a"] * 3))
    assert np.isnan(simulate([0, 0, 0], ["a"] * 3, 20)).all()
    with pytest.raises(ValueError, match="No simulations"):
        null_summary(np.array([np.nan]), 0)


def test_vectorized_simulation_matches_slow_reference():
    probabilities = np.tile([.6, .7, .3, .8, .5, .4], 5)
    games = np.repeat(np.arange(5), 6)
    seed, repetitions = 123, 300
    rng = np.random.default_rng(seed)
    outcomes = np.array([rng.random(repetitions) < p for p in probabilities]).T
    expected = np.array([effect_statistic(row, games) for row in outcomes])
    actual = simulate(probabilities, games, repetitions, seed)
    np.testing.assert_allclose(actual, expected, equal_nan=True)
    np.testing.assert_array_equal(actual, simulate(probabilities, games, repetitions, seed))


def test_upper_tail_p_value_uses_finite_sample_correction():
    summary = null_summary(np.array([-.1, 0, .1, np.nan]), .05)
    assert summary["p_upper"] == .5
    assert summary["undefined_simulations"] == 1


@pytest.mark.parametrize("probabilities", [[-.1, .5], [np.nan, .5], [1.1, .5]])
def test_invalid_probabilities_rejected(probabilities):
    with pytest.raises(ValueError):
        simulate(probabilities, ["a", "a"])


def test_game_bootstrap_preserves_whole_identical_games():
    df = pd.DataFrame({"game_id": np.repeat(np.arange(10), 6), "made": [1, 1, 0, 1, 1, 1]*10})
    assert game_bootstrap(df, repetitions=100)["interval_95"] == [-.5, -.5]


def test_location_model_held_out_outcomes_do_not_affect_own_predictions():
    df = pd.DataFrame({"game_id": np.repeat(np.arange(10), 10),
        "made": [0, 1, 0, 1, 0, 1, 1, 0, 1, 0]*10,
        "distance": [5, 20, 25, 7, 15, 23, 24, 2, 10, 26]*10,
        "zone": ["paint", "three"]*50})
    predictions, metrics, calibration = location_probabilities(df)
    changed = df.copy()
    mask = changed.game_id.eq(0)
    changed.loc[mask, "made"] = 1 - changed.loc[mask, "made"]
    updated, _, _ = location_probabilities(changed)
    np.testing.assert_allclose(predictions[mask], updated[mask])
    assert ((predictions > 0) & (predictions < 1)).all()
    assert calibration.attempts.sum() == len(df)
    assert metrics["folds"] == 5
