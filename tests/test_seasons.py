import json
import numpy as np
import pandas as pd
import pytest

from hot_hand.data import normalize_archive, validate_shots
from hot_hand.seasons import CURRY, KLAY


def test_player_seasons_have_separate_output_paths():
    for property_name in ("shots_path", "analysis_path", "provenance_path", "report_dir"):
        assert getattr(CURRY, property_name) != getattr(KLAY, property_name)
    assert KLAY.archive_name == "NBA_2017_Shots.csv"


def test_validation_uses_selected_player_and_season():
    df = pd.DataFrame({"game_id": ["0021600001"], "game_date": ["2016-11-01"],
        "player_id": [202691], "period": [1], "minutes": [8], "seconds": [30],
        "made": [1], "distance": [25], "zone": ["Above the Break 3"],
        "shot_type": ["3PT Field Goal"], "x": [10.], "y": [28.]})
    assert validate_shots(df, False, KLAY)["makes"] == 1
    with pytest.raises(ValueError, match="Stephen Curry"):
        validate_shots(df, False, CURRY)
    df["game_date"] = "2023-11-01"
    with pytest.raises(ValueError, match="2016-17"):
        validate_shots(df, False, KLAY)


def test_normalization_filters_selected_player():
    raw = pd.DataFrame({"PLAYER_ID": [202691, 201939], "SEASON_2": ["2016-17"]*2,
        "GAME_ID": [21600001]*2, "GAME_DATE": ["11-01-2016"]*2,
        "QUARTER": [1]*2, "MINS_LEFT": [8]*2, "SECS_LEFT": [30]*2,
        "SHOT_MADE": [True, False], "SHOT_DISTANCE": [25]*2,
        "BASIC_ZONE": ["Above the Break 3"]*2, "SHOT_TYPE": ["3PT Field Goal"]*2,
        "LOC_X": [10.]*2, "LOC_Y": [28.]*2})
    normalized = normalize_archive(raw, KLAY)
    assert normalized.player_id.tolist() == [202691]
    assert normalized.game_id.tolist() == ["0021600001"]
    assert normalized.made.tolist() == [1]
    with pytest.raises(ValueError, match="wrong season"):
        normalize_archive(raw, CURRY)


@pytest.mark.parametrize("case,hot_n,hot_m,other_n,other_m", [
    (CURRY, 258, 120, 1113, 499), (KLAY, 279, 137, 1019, 476)])
def test_generated_results_belong_to_selected_season(case, hot_n, hot_m, other_n, other_m):
    path = case.report_dir / "results.json"
    if not path.exists():
        pytest.skip("Analysis artifacts not present")
    result = json.loads(path.read_text(encoding="utf-8"))
    assert result["player"] == case.player
    assert result["season"] == case.season
    assert result["hot"]["attempts"] == hot_n
    assert result["hot"]["makes"] == hot_m
    assert result["other"]["attempts"] == other_n
    assert result["other"]["makes"] == other_m
    assert result["observed_effect"] == pytest.approx(hot_m/hot_n - other_m/other_n)
    simulations = pd.read_csv(case.report_dir / "simulations.csv")
    observed = result["observed_effect"]
    expected_p = (1 + (simulations.location >= observed).sum()) / (1 + len(simulations))
    assert result["location_null"]["p_upper"] == pytest.approx(expected_p)
    assert np.isfinite(simulations.to_numpy()).all()
