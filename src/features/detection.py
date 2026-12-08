"""Detection status of players at possession losses: who is observed and who is estimated."""
import numpy as np
import polars as pl

from src.data.loading import FPS

CORNERS = ["top_left", "bottom_left", "bottom_right", "top_right"]


def possession_losses(events: pl.DataFrame) -> pl.DataFrame:
    """Player possessions ending in `possession_loss`; `frame` is the loss frame (`frame_end`)."""
    return events.filter(
        (pl.col("event_type") == "player_possession") & (pl.col("end_type") == "possession_loss")
    ).select(
        "match_id",
        "event_id",
        pl.col("frame_end").alias("frame"),
        "period",
        "team_id",
        pl.col("player_id").alias("carrier_id"),
        "attacking_side",
        "third_end",
        "x_end",
        "y_end",
    )


def add_staleness(tracking: pl.DataFrame) -> pl.DataFrame:
    """Add seconds since each player's last detection and until their next one (null if none in the period)."""
    det_frame = pl.when(pl.col("is_detected")).then(pl.col("frame"))
    by = ["player_id", "period"]
    return tracking.sort("player_id", "frame").with_columns(
        ((pl.col("frame") - det_frame.forward_fill().over(by)) / FPS).alias("s_since_detected"),
        ((det_frame.backward_fill().over(by) - pl.col("frame")) / FPS).alias("s_to_detected"),
    )


def team_depth_at(
    tracking: pl.DataFrame,
    players: pl.DataFrame,
    losses: pl.DataFrame,
    offset_s: float = 0.0,
) -> pl.DataFrame:
    """Outfield players of the losing team at each loss frame (+ offset), ranked by depth.

    `depth_rank` 1 is the player closest to the losing team's own goal. Tracking is in fixed
    broadcast coordinates, so own goal is at -x when the team attacks left to right, else +x.
    """
    q = losses.select(
        "event_id",
        (pl.col("frame") + round(offset_s * FPS)).alias("frame"),
        pl.col("team_id").alias("loss_team_id"),
        "attacking_side",
    )
    out = (
        q.join(tracking, on="frame", how="inner")
        .join(players, on="player_id", how="left")
        .filter((pl.col("team_id") == pl.col("loss_team_id")) & (pl.col("role") != "GK"))
        .with_columns(
            pl.when(pl.col("attacking_side") == "left_to_right")
            .then(pl.col("x"))
            .otherwise(-pl.col("x"))
            .alias("x_attack")
        )
        .with_columns(pl.col("x_attack").rank("ordinal").over("event_id").alias("depth_rank"))
    )
    return out.drop("loss_team_id")


def in_camera_view(points: np.ndarray, corners: np.ndarray) -> np.ndarray:
    """Whether each (x, y) point lies inside its frame's camera footprint quadrilateral.

    points: (n, 2); corners: (n, 4, 2) in order top_left, bottom_left, bottom_right, top_right.
    Uses the sign of the cross product along each edge, so the quad must be convex.
    """
    a = corners
    b = np.roll(corners, -1, axis=1)
    p = points[:, None, :]
    cross = (b[..., 0] - a[..., 0]) * (p[..., 1] - a[..., 1]) - (b[..., 1] - a[..., 1]) * (
        p[..., 0] - a[..., 0]
    )
    return np.all(cross >= 0, axis=1) | np.all(cross <= 0, axis=1)
