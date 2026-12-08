"""Expected-goals model fitted on the competition's own shots (D10 in notes/crosses_definitions.md).

Shot geometry uses SkillCorner event coordinates, which are normalised so the shooting team
attacks +x. Opponent positions come from tracking at the shot frame, mirrored the same way.
"""
import numpy as np
import polars as pl
from scipy.stats import poisson

from src.data.loading import load_events, load_match_meta, load_players, load_tracking
from src.features.crosses import attack_sign_expr
from src.models.logistic import auc, fit_logistic, log_loss, predict_logistic  # noqa: F401 (re-exported)

POST_HALF_WIDTH = 3.66
GEOMETRY = ["dist", "angle", "header"]
FULL = GEOMETRY + ["n_block", "gk_off_line", "set_piece"]


def goal_angle(x: np.ndarray, y: np.ndarray, goal_x: float) -> np.ndarray:
    """Angle (rad) subtended by the goal mouth from (x, y)."""
    dx = goal_x - x
    return np.abs(np.arctan2(POST_HALF_WIDTH - y, dx) - np.arctan2(-POST_HALF_WIDTH - y, dx))


def in_triangle(p: np.ndarray, a: np.ndarray, b: np.ndarray, c: np.ndarray) -> np.ndarray:
    """Whether points p (n, 2) lie inside triangle abc (edges included)."""
    def side(o, q):
        return (q[0] - o[0]) * (p[:, 1] - o[1]) - (q[1] - o[1]) * (p[:, 0] - o[0])

    d = np.stack([side(a, b), side(b, c), side(c, a)])
    return np.all(d >= 0, axis=0) | np.all(d <= 0, axis=0)


def shot_table(match_id: int) -> pl.DataFrame:
    """One row per shot with geometry and tracking features and the goal label (`goal_for` after the shot)."""
    meta = load_match_meta(match_id)
    goal_x = meta["pitch_length"] / 2
    ev = load_events(match_id)
    shots = ev.filter((pl.col("event_type") == "player_possession") & (pl.col("end_type") == "shot")).select(
        "event_id",
        pl.col("frame_end").alias("frame"),
        "period",
        "team_id",
        "x_end",
        "y_end",
        pl.col("is_header").fill_null(False).alias("header"),
        (pl.col("team_in_possession_phase_type") == "set_play").alias("set_piece"),
        (pl.col("game_interruption_after") == "goal_for").fill_null(False).alias("goal"),
    ).with_columns(attack_sign_expr(meta).alias("sign"))
    players = load_players(match_id).select("player_id", pl.col("team_id").alias("pteam"), (pl.col("role") == "GK").alias("is_gk"))
    opp = (
        shots.select("event_id", "frame", "team_id", "sign")
        .join(load_tracking(match_id).select("frame", "player_id", "x", "y"), on="frame")
        .join(players, on="player_id")
        .filter(pl.col("pteam") != pl.col("team_id"))
        .with_columns((pl.col("x") * pl.col("sign")).alias("ox"), (pl.col("y") * pl.col("sign")).alias("oy"))
    )
    rows = []
    for s in shots.iter_rows(named=True):
        o = opp.filter(pl.col("event_id") == s["event_id"])
        if o.height == 0:
            continue  # no tracking at the shot frame
        p = np.array([s["x_end"], s["y_end"]])
        out = o.filter(~pl.col("is_gk")).select("ox", "oy").to_numpy()
        gk = o.filter(pl.col("is_gk")).select("ox", "oy").to_numpy()
        n_block = int(in_triangle(out, p, np.array([goal_x, POST_HALF_WIDTH]), np.array([goal_x, -POST_HALF_WIDTH])).sum())
        if len(gk):
            u = np.array([goal_x, 0.0]) - p
            u /= max(np.linalg.norm(u), 1e-6)
            rel = gk[0] - p
            gk_off_line = float(min(abs(rel[0] * u[1] - rel[1] * u[0]), 20.0))
        else:
            gk_off_line = 3.0  # typical value when the keeper is missing
        rows.append(
            dict(
                match_id=match_id,
                event_id=s["event_id"],
                frame=s["frame"],
                dist=float(np.hypot(goal_x - p[0], p[1])),
                angle=float(goal_angle(p[:1], p[1:], goal_x)[0]),
                header=float(s["header"]),
                n_block=float(n_block),
                gk_off_line=gk_off_line,
                set_piece=float(s["set_piece"]),
                goal=int(s["goal"]),
            )
        )
    return pl.DataFrame(rows)


def leave_one_match_out(shots: pl.DataFrame, features: list[str] | None, l2: float) -> np.ndarray:
    """Held-out probabilities; features=None gives the constant model (goal rate of the other matches)."""
    y = shots["goal"].to_numpy().astype(float)
    m = shots["match_id"].to_numpy()
    p = np.empty(len(y))
    for mid in np.unique(m):
        test = m == mid
        if features is None:
            p[test] = y[~test].mean()
            continue
        X = shots.select(features).to_numpy()
        p[test] = predict_logistic(fit_logistic(X[~test], y[~test], l2), X[test])
    return p


def calibration_check(y: np.ndarray, p: np.ndarray) -> tuple[float, int, tuple[int, int], bool]:
    """Total xG, goals, 95% Poisson interval of goals given total xG, and whether goals fall inside it."""
    total = float(p.sum())
    lo, hi = poisson.ppf([0.025, 0.975], total)
    goals = int(y.sum())
    return total, goals, (int(lo), int(hi)), bool(lo <= goals <= hi)
