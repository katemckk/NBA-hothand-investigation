"""Download, normalize and validate a configured player-season."""
from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path
from datetime import datetime, timezone
from urllib.request import Request, urlopen
import zipfile

import numpy as np
import pandas as pd
from .seasons import ROOT, CURRY, Season

DATA_PATH = CURRY.shots_path
SOURCE_URL = CURRY.source_url
TOTALS_SOURCE = CURRY.totals_url


def validate_shots(df: pd.DataFrame, require_full_season: bool = True, case: Season = CURRY) -> dict:
    """Fail loudly on missing, ambiguous or incomplete data; never invent order."""
    required = {"game_id", "game_date", "player_id", "period", "minutes", "seconds",
                "made", "distance", "zone", "shot_type", "x", "y"}
    if missing := required - set(df.columns):
        raise ValueError(f"Missing columns: {sorted(missing)}")
    if df.empty or df[list(required)].isna().any().any():
        raise ValueError("Empty data or missing required values")
    if not df["made"].isin([0, 1]).all():
        raise ValueError("Shot outcomes must be 0 or 1")
    if not df["player_id"].eq(case.player_id).all():
        raise ValueError(f"Expected only {case.player}, player {case.player_id}")
    if not np.isfinite(df[["distance", "x", "y"]].to_numpy(dtype=float)).all():
        raise ValueError("Shot coordinates and distances must be finite")
    if (df["distance"] < 0).any() or not df["shot_type"].isin(["2PT Field Goal", "3PT Field Goal"]).all():
        raise ValueError("Invalid distance or field-goal type")
    for col in ["period", "minutes", "seconds"]:
        if not (df[col] == df[col].astype(int)).all():
            raise ValueError(f"Non-integer clock field: {col}")
    limits = np.where(df["period"] <= 4, 12, 5)
    if ((df["period"] < 1) | (df["minutes"] < 0) | (df["minutes"] > limits)
            | ~df["seconds"].between(0, 59)
            | ((df["minutes"] == limits) & (df["seconds"] > 0))).any():
        raise ValueError("Invalid game clock")
    clock = ["game_id", "period", "minutes", "seconds"]
    ties = df.duplicated(clock, keep=False)
    if "event_id" in df:
        if df["event_id"].isna().any() or df.duplicated(["game_id", "event_id"]).any():
            raise ValueError("Missing or duplicate event IDs")
    elif ties.any():
        raise ValueError("Ambiguous shot order: tied clocks require event IDs")
    if df.duplicated().any():
        raise ValueError("Duplicate shots")
    dates = pd.to_datetime(df["game_date"])
    if not dates.between(case.start_date, case.end_date).all():
        raise ValueError(f"Shots fall outside the {case.season} regular season")
    counts = {
        "attempts": len(df), "makes": int(df["made"].sum()),
        "games": int(df["game_id"].nunique()),
        "three_attempts": int(df["shot_type"].eq("3PT Field Goal").sum()),
        "three_makes": int(df.loc[df["shot_type"].eq("3PT Field Goal"), "made"].sum()),
        "tied_clock_rows": int(ties.sum()),
    }
    expected = case.expected_totals
    if require_full_season and any(counts[k] != v for k, v in expected.items()):
        raise ValueError(f"Season totals do not match published figures: {counts}")
    return counts


def order_shots(df: pd.DataFrame) -> pd.DataFrame:
    keys = ["game_date", "game_id", "period", "minutes", "seconds"]
    ascending = [True, True, True, False, False]
    if "event_id" in df:
        keys.append("event_id")
        ascending.append(True)
    return df.sort_values(keys, ascending=ascending, kind="stable").reset_index(drop=True)


def normalize_archive(raw: pd.DataFrame, case: Season = CURRY) -> pd.DataFrame:
    raw = raw.loc[raw["PLAYER_ID"].astype(int).eq(case.player_id)].copy()
    if not raw["SEASON_2"].eq(case.season).all():
        raise ValueError("Archive contains the wrong season")
    out = raw.rename(columns={"GAME_ID": "game_id", "GAME_DATE": "game_date",
        "PLAYER_ID": "player_id", "QUARTER": "period", "MINS_LEFT": "minutes",
        "SECS_LEFT": "seconds", "SHOT_DISTANCE": "distance", "BASIC_ZONE": "zone",
        "SHOT_TYPE": "shot_type", "LOC_X": "x", "LOC_Y": "y"})
    out["made"] = raw["SHOT_MADE"].astype(str).str.lower().map({"true": 1, "false": 0})
    out["game_date"] = pd.to_datetime(out["game_date"], format="%m-%d-%Y").dt.strftime("%Y-%m-%d")
    out["game_id"] = out["game_id"].astype(str).str.zfill(10)
    # This archive already uses feet: hoop at (0, 5.25), baseline y=0.
    return out[["game_id", "game_date", "player_id", "period", "minutes", "seconds",
                "made", "distance", "zone", "shot_type", "x", "y"]]


def fetch_data(source: str = "archive", archive_path: Path | None = None, case: Season = CURRY) -> dict:
    if source == "archive":
        if archive_path:
            payload = Path(archive_path).read_bytes()
        else:
            with urlopen(Request(case.source_url, headers={"User-Agent": "nba-hot-hand/0.2"}), timeout=60) as response:
                payload = response.read()
        with zipfile.ZipFile(io.BytesIO(payload)) as archive:
            raw = pd.read_csv(archive.open(case.archive_name), dtype={"GAME_ID": str})
        df = normalize_archive(raw, case)
        url = case.source_url
    elif source == "nba":
        from nba_api.stats.endpoints import shotchartdetail
        result = shotchartdetail.ShotChartDetail(
            team_id=0, player_id=case.player_id, season_nullable=case.season,
            season_type_all_star="Regular Season", context_measure_simple="FGA", timeout=30)
        raw = result.get_data_frames()[0]
        payload = raw.to_csv(index=False).encode()
        df = raw.rename(columns={"GAME_ID": "game_id", "GAME_DATE": "game_date",
            "GAME_EVENT_ID": "event_id", "PLAYER_ID": "player_id", "PERIOD": "period",
            "MINUTES_REMAINING": "minutes", "SECONDS_REMAINING": "seconds",
            "SHOT_MADE_FLAG": "made", "SHOT_DISTANCE": "distance", "SHOT_ZONE_BASIC": "zone",
            "SHOT_TYPE": "shot_type", "LOC_X": "x", "LOC_Y": "y"}).copy()
        df["game_date"] = pd.to_datetime(df["game_date"], format="%Y%m%d").dt.strftime("%Y-%m-%d")
        df["game_id"] = df["game_id"].astype(str).str.zfill(10)
        # NBA native coordinates are tenths of feet, centered at the hoop.
        df["x"] = df["x"] / 10
        df["y"] = df["y"] / 10 + 5.25
        df = df[["game_id", "game_date", "event_id", "player_id", "period", "minutes",
                 "seconds", "made", "distance", "zone", "shot_type", "x", "y"]]
        url = "https://stats.nba.com/stats/shotchartdetail"
    else:
        raise ValueError("source must be archive or nba")
    counts = validate_shots(df, case=case)
    df = order_shots(df)
    case.processed_dir.mkdir(parents=True, exist_ok=True)
    df.to_csv(case.shots_path, index=False, float_format="%.4f")
    raw_dir = ROOT / "data/raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    (raw_dir / (f"nba_{case.end_year}.zip" if source == "archive" else f"nba_{case.key}.csv")).write_bytes(payload)
    metadata = {"source": source, "url": url, "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_sha256": hashlib.sha256(payload).hexdigest(),
        "processed_sha256": hashlib.sha256(case.shots_path.read_bytes()).hexdigest(),
        "case": case.key, "player": case.player, "season": case.season,
        "totals_reference": case.totals_url, "validation": counts,
        "coordinates": "feet; hoop at (0, 5.25), baseline at y=0"}
    case.provenance_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return metadata


def load_shots(case: Season = CURRY) -> pd.DataFrame:
    if not case.shots_path.exists():
        raise FileNotFoundError(f"Run: hot-hand fetch --case {case.key} --source archive")
    df = pd.read_csv(case.shots_path, dtype={"game_id": str})
    validate_shots(df, case=case)
    return order_shots(df)
