"""Small, inspectable statistical functions. All effects are proportions."""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, log_loss
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


def prior_streaks(made, games) -> np.ndarray:
    """Streak BEFORE each shot; a game's first attempt has streak zero."""
    result = np.zeros(len(made), dtype=int)
    run = 0
    previous_game = None
    for i, (outcome, game) in enumerate(zip(made, games, strict=True)):
        if game != previous_game:
            run = 0
        result[i] = run
        run = run + 1 if outcome else 0
        previous_game = game
    return result


def eligible_mask(games) -> np.ndarray:
    games = np.asarray(games)
    return np.r_[False, games[1:] == games[:-1]]


def effect_statistic(made, games, threshold: int = 2) -> float:
    outcomes = np.asarray(made)
    eligible = eligible_mask(games)
    hot = (prior_streaks(outcomes, games) >= threshold) & eligible
    other = eligible & ~hot
    if not hot.any() or not other.any():
        return float("nan")
    return float(outcomes[hot].mean() - outcomes[other].mean())


def streak_table(df: pd.DataFrame) -> pd.DataFrame:
    streaks = prior_streaks(df.made, df.game_id)
    rows = []
    for length, label in [(0, "0"), (1, "1"), (2, "2"), (3, "3+")]:
        mask = eligible_mask(df.game_id) & (np.minimum(streaks, 3) == length)
        count = int(mask.sum())
        makes = int(df.loc[mask, "made"].sum())
        rows.append({"prior_makes": label, "attempts": count, "makes": makes,
                     "fg_pct": makes / count if count else None})
    return pd.DataFrame(rows)


def simulate(probabilities, games, repetitions: int = 10000, seed: int = 30,
             threshold: int = 2) -> np.ndarray:
    """Simulate independent shots; rebuild each simulation's own streaks.

    Vectorize across simulations, loop over chronological attempts. This avoids
    allocating a repetitions-by-shots matrix and keeps game resets explicit.
    """
    if repetitions < 1 or threshold < 1:
        raise ValueError("repetitions and threshold must be positive")
    probabilities = np.asarray(probabilities, dtype=float)
    games = np.asarray(games)
    if len(probabilities) != len(games) or not len(games):
        raise ValueError("Need one probability per shot")
    if not np.isfinite(probabilities).all() or ((probabilities < 0) | (probabilities > 1)).any():
        raise ValueError("Probabilities must lie between 0 and 1")
    rng = np.random.default_rng(seed)
    run = np.zeros(repetitions, dtype=int)
    hot_n = np.zeros(repetitions, dtype=int)
    hot_m = hot_n.copy()
    other_n = hot_n.copy()
    other_m = hot_n.copy()
    for i, probability in enumerate(probabilities):
        first = i == 0 or games[i] != games[i - 1]
        if first:
            run[:] = 0
        made = rng.random(repetitions) < probability
        if not first:
            hot = run >= threshold
            hot_n += hot
            hot_m += hot & made
            other_n += ~hot
            other_m += ~hot & made
        run = np.where(made, run + 1, 0)
    valid = (hot_n > 0) & (other_n > 0)
    effects = np.full(repetitions, np.nan)
    effects[valid] = hot_m[valid] / hot_n[valid] - other_m[valid] / other_n[valid]
    return effects


def null_summary(effects: np.ndarray, observed: float) -> dict:
    valid = effects[np.isfinite(effects)]
    if not len(valid):
        raise ValueError("No simulations have both comparison groups")
    return {"mean": float(valid.mean()), "interval_95": np.quantile(valid, [.025, .975]).tolist(),
        "p_upper": float((1 + (valid >= observed).sum()) / (len(valid) + 1)),
        "valid_simulations": len(valid), "undefined_simulations": len(effects) - len(valid)}


def location_probabilities(df: pd.DataFrame) -> tuple[np.ndarray, dict, pd.DataFrame]:
    """Five folds by game, so no game's outcomes train its own predictions.

    Regularized logistic regression: standardized distance + one-hot court zone.
    No streak, current outcome, future result, or game ID enters the features.
    """
    predictions = np.zeros(len(df))
    baseline = np.zeros(len(df))
    folds = GroupKFold(n_splits=5)
    for train, test in folds.split(df, df.made, groups=df.game_id):
        model = make_pipeline(
            ColumnTransformer([
                ("distance", StandardScaler(), ["distance"]),
                ("zone", OneHotEncoder(handle_unknown="ignore"), ["zone"]),
            ]),
            LogisticRegression(max_iter=2000),
        )
        model.fit(df.iloc[train], df.made.iloc[train])
        predictions[test] = model.predict_proba(df.iloc[test])[:, 1]
        baseline[test] = df.made.iloc[train].mean()
    calibration = pd.DataFrame({"predicted": predictions, "made": df.made})
    calibration["bin"] = pd.qcut(calibration.predicted, q=5, duplicates="drop")
    calibration = calibration.groupby("bin", observed=True).agg(
        predicted=("predicted", "mean"), actual=("made", "mean"), attempts=("made", "size")
    ).reset_index(drop=True)
    metrics = {"folds": 5, "split": "GroupKFold by game",
        "brier_location": float(brier_score_loss(df.made, predictions)),
        "brier_baseline": float(brier_score_loss(df.made, baseline)),
        "log_loss_location": float(log_loss(df.made, predictions)),
        "log_loss_baseline": float(log_loss(df.made, baseline))}
    return predictions, metrics, calibration


def game_bootstrap(df: pd.DataFrame, threshold: int = 2, repetitions: int = 2000,
                   seed: int = 31) -> dict:
    """Resample entire games, preserving within-game dependence and shot weights."""
    hot = (prior_streaks(df.made, df.game_id) >= threshold) & eligible_mask(df.game_id)
    other = eligible_mask(df.game_id) & ~hot
    counts = pd.DataFrame({"game": df.game_id, "hot_n": hot.astype(int),
        "hot_m": hot * df.made, "other_n": other.astype(int), "other_m": other * df.made})
    sums = counts.groupby("game").sum().to_numpy()
    rng = np.random.default_rng(seed)
    sampled = sums[rng.integers(0, len(sums), size=(repetitions, len(sums)))].sum(axis=1)
    valid = (sampled[:, 0] > 0) & (sampled[:, 2] > 0)
    effects = sampled[valid, 1] / sampled[valid, 0] - sampled[valid, 3] / sampled[valid, 2]
    return {"interval_95": np.quantile(effects, [.025, .975]).tolist(),
            "repetitions": repetitions, "valid_repetitions": int(valid.sum())}
