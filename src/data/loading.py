"""Loaders for the SkillCorner match files in data/raw (tracking, events, match metadata)."""
import json
from pathlib import Path

import polars as pl

RAW_DIR = Path("data/raw")
PROCESSED_DIR = Path("data/processed")
FPS = 10

# Explicit schema: early frames are often all-null, which breaks polars' schema inference.
TRACKING_SCHEMA = {
    "frame": pl.Int64,
    "timestamp": pl.String,
    "period": pl.Int64,
    "ball_data": pl.Struct({"x": pl.Float64, "y": pl.Float64, "z": pl.Float64, "is_detected": pl.Boolean}),
    "possession": pl.Struct({"player_id": pl.Int64, "group": pl.String}),
    "image_corners_projection": pl.Struct(
        {f"{a}_{c}": pl.Float64 for c in ["top_left", "bottom_left", "bottom_right", "top_right"] for a in "xy"}
    ),
    "player_data": pl.List(
        pl.Struct({"x": pl.Float64, "y": pl.Float64, "player_id": pl.Int64, "is_detected": pl.Boolean})
    ),
}


def match_ids() -> list[int]:
    """IDs of all matches listed in matches.json."""
    with open(RAW_DIR / "matches.json", encoding="utf-8") as f:
        return [m["id"] for m in json.load(f)]


def _match_file(match_id: int, suffix: str) -> Path:
    return RAW_DIR / "matches" / str(match_id) / f"{match_id}_{suffix}"


def load_match_meta(match_id: int) -> dict:
    """Raw match.json as a dict."""
    with open(_match_file(match_id, "match.json"), encoding="utf-8") as f:
        return json.load(f)


def load_players(match_id: int) -> pl.DataFrame:
    """One row per player: player_id, team_id, role acronym, position group."""
    meta = load_match_meta(match_id)
    return pl.DataFrame(
        [
            {
                "player_id": p["id"],
                "team_id": p["team_id"],
                "role": p["player_role"]["acronym"],
                "position_group": p["player_role"]["position_group"],
            }
            for p in meta["players"]
        ]
    )


def load_events(match_id: int) -> pl.DataFrame:
    """Dynamic events CSV. Event coordinates are normalised so the possessing team attacks left to right."""
    return pl.read_csv(_match_file(match_id, "dynamic_events.csv"), infer_schema_length=None)


def load_tracking(match_id: int, cache: bool = True) -> pl.DataFrame:
    """Player tracking in long format: frame, period, player_id, x, y, is_detected.

    Coordinates are pitch-centred metres in fixed broadcast orientation (they do not flip with
    attacking direction). Frames without player data are dropped. Cached as parquet.
    """
    cache_path = PROCESSED_DIR / "tracking" / f"{match_id}.parquet"
    if cache and cache_path.exists():
        return pl.read_parquet(cache_path)

    raw = pl.read_ndjson(_match_file(match_id, "tracking_extrapolated.jsonl"), schema=TRACKING_SCHEMA)
    df = (
        raw.select("frame", "period", "player_data")
        .explode("player_data")
        .drop_nulls("player_data")
        .unnest("player_data")
        .select("frame", "period", "player_id", "x", "y", "is_detected")
        .sort("player_id", "frame")
    )
    if cache:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        df.write_parquet(cache_path)
    return df


def load_ball(match_id: int, cache: bool = True) -> pl.DataFrame:
    """Ball per frame: frame, period, x, y, z, is_detected, possession_group. Frames without a ball are dropped."""
    cache_path = PROCESSED_DIR / "ball" / f"{match_id}.parquet"
    if cache and cache_path.exists():
        return pl.read_parquet(cache_path)

    raw = pl.read_ndjson(_match_file(match_id, "tracking_extrapolated.jsonl"), schema=TRACKING_SCHEMA)
    df = (
        raw.select(
            "frame",
            "period",
            pl.col("ball_data").struct.field("x"),
            pl.col("ball_data").struct.field("y"),
            pl.col("ball_data").struct.field("z"),
            pl.col("ball_data").struct.field("is_detected"),
            pl.col("possession").struct.field("group").alias("possession_group"),
        )
        .drop_nulls(["x", "y"])
        .sort("frame")
    )
    if cache:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        df.write_parquet(cache_path)
    return df


def load_phases(match_id: int) -> pl.DataFrame:
    """Phases of play CSV."""
    return pl.read_csv(_match_file(match_id, "phases_of_play.csv"), infer_schema_length=None)


def attack_sign(meta: dict, team_id: int, period: int) -> float:
    """+1 if the team attacks towards +x in this period (broadcast coordinates), else -1."""
    home_side = meta["home_team_side"][period - 1]
    home_ltr = home_side == "left_to_right"
    is_home = team_id == meta["home_team"]["id"]
    return 1.0 if home_ltr == is_home else -1.0


def load_camera(match_id: int) -> pl.DataFrame:
    """Per-frame camera footprint on the pitch (x/y of its four corners), broadcast coordinates."""
    raw = pl.read_ndjson(_match_file(match_id, "tracking_extrapolated.jsonl"), schema=TRACKING_SCHEMA)
    return raw.select("frame", "image_corners_projection").unnest("image_corners_projection").drop_nulls()
