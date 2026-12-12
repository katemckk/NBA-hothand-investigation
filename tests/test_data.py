import pandas as pd
import pytest
from hot_hand.data import order_shots, validate_shots


@pytest.fixture
def shots():
    return pd.DataFrame({"game_id": ["0022300001"]*3, "game_date": ["2023-11-01"]*3,
        "player_id": [201939]*3, "period": [1, 1, 2], "minutes": [8, 7, 11],
        "seconds": [30, 20, 40], "made": [1, 0, 1], "distance": [5, 25, 3],
        "zone": ["Restricted Area", "Above the Break 3", "Restricted Area"],
        "shot_type": ["2PT Field Goal", "3PT Field Goal", "2PT Field Goal"],
        "x": [0., 10., 1.], "y": [6., 28., 7.]})


def test_clock_sort_crosses_quarters_correctly(shots):
    shuffled = shots.iloc[[2, 0, 1]]
    assert order_shots(shuffled).minutes.tolist() == [8, 7, 11]


def test_tied_clock_without_events_fails(shots):
    shots.loc[1, ["minutes", "seconds"]] = [8, 30]
    with pytest.raises(ValueError, match="Ambiguous"):
        validate_shots(shots, False)
    shots["event_id"] = [10, 11, 50]
    assert validate_shots(shots, False)["tied_clock_rows"] == 2


def test_incomplete_season_rejected(shots):
    with pytest.raises(ValueError, match="totals"):
        validate_shots(shots)


def test_missing_and_invalid_outcomes_rejected(shots):
    shots.loc[0, "made"] = 2
    with pytest.raises(ValueError, match="outcomes"):
        validate_shots(shots, False)
    with pytest.raises(ValueError, match="Missing columns"):
        validate_shots(shots.drop(columns="game_id"), False)


def test_overtime_clock_validation(shots):
    shots.loc[2, "period"] = 5
    with pytest.raises(ValueError, match="clock"):
        validate_shots(shots, False)
