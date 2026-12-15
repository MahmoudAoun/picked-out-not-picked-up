"""Cross situations, cross runners and runner-defender duels.

Definitions and thresholds are pre-registered in notes/crosses_definitions.md (D1-D7).
Tracking is in fixed broadcast coordinates; "attacking frame" means multiplied by the team's
attack sign so that the team attacks +x. Box and third boundaries are measured from each
match's goal line (pitches are 104-106 m long).
"""
import numpy as np
import polars as pl

from src.data.loading import FPS, load_events, load_players

BOX_DEPTH = 16.5
BOX_HALF_WIDTH = 20.16
GOAL_AREA_HALF_WIDTH = 9.16
BYLINE_ZONE = 11.0
CONTROL_RADIUS = 1.5
RELEASE_SPEED = 8.0
FLIGHT_S = 3.0


def _hypot(ax: str, ay: str, bx: str, by: str) -> pl.Expr:
    return ((pl.col(ax) - pl.col(bx)) ** 2 + (pl.col(ay) - pl.col(by)) ** 2).sqrt()


def attack_sign_expr(meta: dict, team_col: str = "team_id", period_col: str = "period") -> pl.Expr:
    """+1 where the team attacks +x in that period, else -1 (vectorised `attack_sign`)."""
    home_id = meta["home_team"]["id"]
    home_ltr = pl.col(period_col).replace_strict(
        {i + 1: s == "left_to_right" for i, s in enumerate(meta["home_team_side"])}, return_dtype=pl.Boolean
    )
    return pl.when((pl.col(team_col) == home_id) == home_ltr).then(1.0).otherwise(-1.0)


# --- SkillCorner-labelled crosses (S) ---------------------------------------------------------

def skillcorner_cross_runs(events: pl.DataFrame) -> pl.DataFrame:
    """One row per `cross_receiver` run, with its cross situation (the associated possession)."""
    runs = events.filter(
        (pl.col("event_type") == "off_ball_run") & (pl.col("event_subtype") == "cross_receiver")
    ).select(
        "match_id",
        pl.col("event_id").alias("run_id"),
        pl.col("player_id").alias("runner_id"),
        "team_id",
        "period",
        pl.col("frame_start").alias("t_s"),
        pl.col("frame_end").alias("run_end"),
        pl.col("associated_player_possession_event_id").alias("possession_id"),
        "targeted",
        "received",
        "received_in_space",
        "lead_to_shot",
        "lead_to_goal",
        "xthreat",
        "separation_start",
        "separation_end",
    )
    poss = events.filter(pl.col("event_type") == "player_possession").select(
        pl.col("event_id").alias("possession_id"),
        pl.col("frame_end").alias("t_d"),
        pl.col("player_id").alias("carrier_id"),
        "end_type",
        pl.col("team_in_possession_phase_type").alias("phase"),
    )
    return runs.join(poss, on="possession_id", how="left")


def skillcorner_crosses(runs: pl.DataFrame) -> pl.DataFrame:
    """One row per cross situation (possession with at least one cross run)."""
    return runs.group_by("match_id", "possession_id").agg(
        pl.col("t_d").first(),
        pl.col("team_id").first(),
        pl.col("period").first(),
        pl.col("carrier_id").first(),
        pl.col("end_type").first(),
        pl.col("phase").first(),
        pl.col("runner_id").alias("runner_ids"),
    )


# --- Tracking-only detection (T) --------------------------------------------------------------

def add_speed(tracking: pl.DataFrame, smooth: int = 3) -> pl.DataFrame:
    """Add speed (m/s) from a centred rolling mean of positions; null across frame gaps."""
    by = ["player_id", "period"]
    t = tracking.sort("player_id", "frame").with_columns(
        pl.col("x").rolling_mean(smooth, center=True, min_samples=1).over(by).alias("_xs"),
        pl.col("y").rolling_mean(smooth, center=True, min_samples=1).over(by).alias("_ys"),
    )
    step = ((pl.col("_xs").diff() ** 2 + pl.col("_ys").diff() ** 2).sqrt() * FPS).over(by)
    gap = pl.col("frame").diff().over(by)
    return t.with_columns(pl.when(gap == 1).then(step).alias("speed")).drop("_xs", "_ys")


def ball_carrier(ball: pl.DataFrame, tracking: pl.DataFrame) -> pl.DataFrame:
    """Nearest player to the ball in each frame: carrier_id, carrier position and distance."""
    return (
        ball.select("frame", "period", pl.col("x").alias("bx"), pl.col("y").alias("by"))
        .join(tracking.select("frame", "player_id", "x", "y"), on="frame")
        .with_columns(_hypot("x", "y", "bx", "by").alias("carrier_d"))
        .sort("frame", "carrier_d")
        .group_by("frame", maintain_order=True)
        .first()
        .rename({"player_id": "carrier_id", "x": "cx", "y": "cy"})
    )


def detect_releases(ball: pl.DataFrame, tracking: pl.DataFrame) -> pl.DataFrame:
    """Frames where the carrier (within CONTROL_RADIUS) releases the ball faster than RELEASE_SPEED.

    The returned `frame` is the last frame in control (the delivery frame t_d).
    """
    c = ball_carrier(ball, tracking)
    nxt = ball.select((pl.col("frame") - 1).alias("frame"), pl.col("x").alias("bx1"), pl.col("y").alias("by1"))
    carrier_next = tracking.select(
        (pl.col("frame") - 1).alias("frame"), pl.col("player_id").alias("carrier_id"), pl.col("x").alias("cx1"), pl.col("y").alias("cy1")
    )
    return (
        c.join(nxt, on="frame")
        .join(carrier_next, on=["frame", "carrier_id"])
        .with_columns(
            (_hypot("bx1", "by1", "bx", "by") * FPS).alias("ball_speed"),
            _hypot("bx1", "by1", "cx1", "cy1").alias("d_next"),
        )
        .filter(
            (pl.col("carrier_d") <= CONTROL_RADIUS)
            & (pl.col("d_next") > CONTROL_RADIUS)
            & (pl.col("ball_speed") > RELEASE_SPEED)
        )
        .select("frame", "period", "carrier_id", "cx", "cy", "ball_speed")
    )


def _in_box(x_att: pl.Expr, y: pl.Expr, half: float, margin: float = 0.0) -> pl.Expr:
    return (x_att >= half - BOX_DEPTH - margin) & (y.abs() <= BOX_HALF_WIDTH + margin)


def _in_intervals(frames: np.ndarray, starts: np.ndarray, ends: np.ndarray) -> np.ndarray:
    """Whether each frame lies in any [start, end] interval (intervals sorted by start, non-overlapping)."""
    if len(starts) == 0:
        return np.zeros(len(frames), dtype=bool)
    i = np.searchsorted(starts, frames, side="right") - 1
    return (i >= 0) & (frames <= ends[np.clip(i, 0, None)])


def detect_crosses(
    ball: pl.DataFrame, tracking: pl.DataFrame, players: pl.DataFrame, meta: dict, phases: pl.DataFrame
) -> pl.DataFrame:
    """Tracking-only cross situations (D1 T): wide or byline release that reaches the box within FLIGHT_S."""
    half = meta["pitch_length"] / 2
    rel = (
        detect_releases(ball, tracking)
        .join(players.select("player_id", "team_id"), left_on="carrier_id", right_on="player_id")
        .with_columns(attack_sign_expr(meta).alias("sign"))
        .with_columns((pl.col("cx") * pl.col("sign")).alias("x_att"), pl.col("cy").abs().alias("y_abs"))
        .filter(
            ((pl.col("x_att") >= half / 3) & (pl.col("y_abs") >= BOX_HALF_WIDTH))
            | ((pl.col("x_att") >= half - BYLINE_ZONE) & (pl.col("y_abs") >= GOAL_AREA_HALF_WIDTH))
        )
    )
    sp = phases.filter(pl.col("team_in_possession_phase_type") == "set_play").sort("frame_start")
    keep = ~_in_intervals(rel["frame"].to_numpy(), sp["frame_start"].to_numpy(), sp["frame_end"].to_numpy())
    rel = rel.filter(pl.Series(keep))
    if rel.height == 0:
        return rel.with_columns(pl.lit(None, dtype=pl.Int64).alias("t_d"))

    n = int(FLIGHT_S * FPS)
    path = (
        rel.select(pl.col("frame").alias("t_d"), "team_id", "sign", pl.int_ranges(pl.col("frame") + 1, pl.col("frame") + n + 1).alias("frame"))
        .explode("frame", empty_as_null=True)
        .join(ball.select("frame", pl.col("x").alias("bx"), pl.col("y").alias("by")), on="frame")
    )
    ball_in_box = path.filter(_in_box(pl.col("bx") * pl.col("sign"), pl.col("by"), half)).select("t_d").unique()
    team_pos = tracking.join(players.select("player_id", pl.col("team_id").alias("pteam")), on="player_id")
    near_attacker = (
        path.join(team_pos, on="frame")
        .filter(
            (pl.col("pteam") == pl.col("team_id"))
            & _in_box(pl.col("x") * pl.col("sign"), pl.col("y"), half)
            & (_hypot("x", "y", "bx", "by") <= 2.0)
        )
        .select("t_d")
        .unique()
    )
    hit = pl.concat([ball_in_box, near_attacker]).unique()
    out = rel.rename({"frame": "t_d"}).join(hit, on="t_d", how="semi").sort("team_id", "t_d")
    # One cross per release chain: drop releases within 1 s of the previous one by the same team.
    out = out.filter(pl.col("t_d").diff().over("team_id").fill_null(10**9) >= FPS)
    return out.select("t_d", "period", "team_id", "carrier_id", "cx", "cy", "x_att", "y_abs", "ball_speed", "sign")


def detect_runners(
    crosses: pl.DataFrame, tracking_speed: pl.DataFrame, players: pl.DataFrame, meta: dict, window_s: float = 3.0
) -> pl.DataFrame:
    """Tracking-only runners (D3 T) for each tracking-detected cross: one row per (t_d, runner_id)."""
    half = meta["pitch_length"] / 2
    w = int(window_s * FPS)
    outfield = players.filter(pl.col("role") != "GK").select("player_id", pl.col("team_id").alias("pteam"))
    cand = (
        crosses.select("t_d", "team_id", "sign", "carrier_id", pl.int_ranges(pl.col("t_d") - w, pl.col("t_d") + 1).alias("frame"))
        .explode("frame", empty_as_null=True)
        .join(tracking_speed.select("frame", "player_id", "x", "y", "speed"), on="frame")
        .join(outfield, on="player_id")
        .filter((pl.col("pteam") == pl.col("team_id")) & (pl.col("player_id") != pl.col("carrier_id")))
        .with_columns(
            (pl.col("x") * pl.col("sign")).alias("x_att"),
            ((half - pl.col("x") * pl.col("sign")) ** 2 + pl.col("y") ** 2).sqrt().alias("d_goal"),
        )
        .sort("t_d", "player_id", "frame")
    )
    agg = cand.group_by("t_d", "player_id").agg(
        pl.col("frame").first().alias("f0"),
        pl.col("frame").last().alias("f1"),
        pl.col("d_goal").first().alias("d_goal_0"),
        pl.col("d_goal").last().alias("d_goal_1"),
        pl.col("x_att").last().alias("x_att_1"),
        pl.col("y").last().abs().alias("y_abs_1"),
        pl.col("speed").max().alias("peak_speed"),
    )
    return agg.filter(
        (pl.col("f1") == pl.col("t_d"))
        & (pl.col("x_att_1") >= half - BOX_DEPTH - 5.0)
        & (pl.col("y_abs_1") <= BOX_HALF_WIDTH + 5.0)
        & (pl.col("d_goal_0") - pl.col("d_goal_1") >= 6.0)
        & (pl.col("peak_speed") >= 4.0)
    ).select("t_d", pl.col("player_id").alias("runner_id"), "peak_speed", (pl.col("d_goal_0") - pl.col("d_goal_1")).alias("closing_m"))


# --- Runner-defender duel (D6, D7) -----------------------------------------------------------

def duel_frames(runs: pl.DataFrame, tracking: pl.DataFrame, players: pl.DataFrame, meta: dict) -> pl.DataFrame:
    """Per run and frame in [lo, hi]: runner position and every opponent's distance and goal-side flag.

    `runs` needs run_id, runner_id, team_id, period, lo, hi. Goal-side = the defender is closer
    than the runner to the centre of the goal the runner attacks. Includes the GK (flag `is_gk`).
    """
    half = meta["pitch_length"] / 2
    pos = tracking.select("frame", "player_id", "x", "y", "is_detected")
    roles = players.select("player_id", pl.col("team_id").alias("pteam"), (pl.col("role") == "GK").alias("is_gk"))
    r = (
        runs.with_columns(attack_sign_expr(meta).alias("sign"))
        .select("run_id", "runner_id", "team_id", "sign", pl.int_ranges("lo", pl.col("hi") + 1).alias("frame"))
        .explode("frame", empty_as_null=True)
        .join(pos.rename({"player_id": "runner_id", "x": "rx", "y": "ry", "is_detected": "runner_det"}), on=["frame", "runner_id"])
        .with_columns((pl.col("sign") * half).alias("goal_x"))
    )
    return (
        r.join(pos, on="frame")
        .join(roles, on="player_id")
        .filter(pl.col("pteam") != pl.col("team_id"))
        .with_columns(
            _hypot("x", "y", "rx", "ry").alias("dist"),
            (
                ((pl.col("x") - pl.col("goal_x")) ** 2 + pl.col("y") ** 2).sqrt()
                < ((pl.col("rx") - pl.col("goal_x")) ** 2 + pl.col("ry") ** 2).sqrt()
            ).alias("goal_side"),
        )
        .select("run_id", "frame", "runner_id", "runner_det", "player_id", "is_gk", "is_detected", "dist", "goal_side")
    )


def duel_summary(frames: pl.DataFrame) -> pl.DataFrame:
    """Per run and frame: nearest and second-nearest goal-side outfield defender, nearest opponent, observation."""
    outfield = frames.filter(~pl.col("is_gk"))
    gs = (
        outfield.filter(pl.col("goal_side"))
        .sort("run_id", "frame", "dist")
        .group_by("run_id", "frame", maintain_order=True)
        .agg(
            pl.col("player_id").first().alias("gs1_id"),
            pl.col("dist").first().alias("gs1_d"),
            pl.col("dist").slice(1, 1).first().alias("gs2_d"),
        )
    )
    near3 = (
        outfield.sort("run_id", "frame", "dist")
        .group_by("run_id", "frame", maintain_order=True)
        .agg(pl.col("runner_det").first(), pl.col("is_detected").head(3).all().alias("near3_det"))
    )
    any_opp = frames.group_by("run_id", "frame").agg(pl.col("dist").min().alias("closest_opp_d"))
    return near3.join(gs, on=["run_id", "frame"], how="left").join(any_opp, on=["run_id", "frame"], how="left").sort("run_id", "frame")


def delivery_positions(runs: pl.DataFrame, tracking: pl.DataFrame, meta: dict) -> pl.DataFrame:
    """Runner and crosser positions at t_d in the attacking frame (K1 location features).

    `runs` needs run_id, runner_id, carrier_id, team_id, period, t_d. runner_y_rel > 0 means the
    runner is on the crosser's side of the pitch (near post).
    """
    pos = tracking.select("frame", "player_id", "x", "y")
    return (
        runs.with_columns(attack_sign_expr(meta).alias("sign"))
        .join(pos.rename({"frame": "t_d", "player_id": "runner_id", "x": "rx", "y": "ry"}), on=["t_d", "runner_id"])
        .join(pos.rename({"frame": "t_d", "player_id": "carrier_id", "x": "cx", "y": "cy"}), on=["t_d", "carrier_id"])
        .with_columns(
            (pl.col("rx") * pl.col("sign")).alias("runner_x"),
            (pl.col("ry") * pl.col("sign")).alias("_ry"),
            (pl.col("cx") * pl.col("sign")).alias("crosser_x"),
            (pl.col("cy") * pl.col("sign")).alias("_cy"),
        )
        .with_columns(
            (pl.col("_ry") * pl.col("_cy").sign()).alias("runner_y_rel"),
            pl.col("_cy").abs().alias("crosser_y_abs"),
        )
        .select("run_id", "runner_x", "runner_y_rel", "crosser_x", "crosser_y_abs")
    )


# --- Run features for "who is picked out / who wins the ball" (H1-H3) -------------------------

SPEED_WINDOW_S = 0.3
CLOSING_WINDOW_S = 0.5


def run_features(runs: pl.DataFrame, tracking: pl.DataFrame, gs1_at_td: pl.DataFrame, meta: dict) -> pl.DataFrame:
    """Runner speed, closing speed on goal and blind side at the delivery frame t_d.

    Same definitions as the discovery analysis (notebooks/05_who_is_picked_out.py), fixed for H1-H3
    in notes/crosses_definitions.md. `runs` needs run_id, runner_id, carrier_id, team_id, period, t_d;
    `gs1_at_td` gives run_id and gs1_id (nearest goal-side outfield defender at t_d, from
    `duel_summary`). Returns run_id and:
    - speed: runner displacement over the last 0.3 s before t_d, in m/s;
    - closing_speed: reduction of the runner's distance to the centre of the goal he attacks over the
      last 0.5 s, in m/s (positive = getting closer);
    - blind_side: angle at gs1 between the crosser (the ball) and the runner is above 90 degrees;
      null when there is no goal-side outfield defender.
    Only tracking up to t_d is used.
    """
    half = meta["pitch_length"] / 2
    k_speed, k_close = round(SPEED_WINDOW_S * FPS), round(CLOSING_WINDOW_S * FPS)
    pos = tracking.select("frame", "player_id", "x", "y")

    def at(df: pl.DataFrame, offset: int, who: str, pre: str) -> pl.DataFrame:
        return (
            df.with_columns((pl.col("t_d") - offset).alias("_f"))
            .join(pos.rename({"frame": "_f", "player_id": who, "x": f"{pre}x", "y": f"{pre}y"}), on=["_f", who], how="left")
            .drop("_f")
        )

    r = runs.select("run_id", "runner_id", "carrier_id", "team_id", "period", "t_d").with_columns(attack_sign_expr(meta).alias("sign"))
    r = at(at(at(r, 0, "runner_id", "r0"), k_close, "runner_id", "r5"), k_speed, "runner_id", "r3")
    r = at(r, 0, "carrier_id", "c0")
    r = r.join(gs1_at_td.select("run_id", "gs1_id"), on="run_id", how="left")
    r = at(r, 0, "gs1_id", "d")

    def dgoal(px: str, py: str) -> pl.Expr:
        return ((half - pl.col(px) * pl.col("sign")) ** 2 + pl.col(py) ** 2).sqrt()

    v1x, v1y = pl.col("c0x") - pl.col("dx"), pl.col("c0y") - pl.col("dy")
    v2x, v2y = pl.col("r0x") - pl.col("dx"), pl.col("r0y") - pl.col("dy")
    return r.select(
        "run_id",
        (_hypot("r0x", "r0y", "r3x", "r3y") / (k_speed / FPS)).alias("speed"),
        ((dgoal("r5x", "r5y") - dgoal("r0x", "r0y")) / (k_close / FPS)).alias("closing_speed"),
        pl.when(pl.col("gs1_id").is_null()).then(None).otherwise((v1x * v2x + v1y * v2y) < 0).alias("blind_side"),
    )


# --- What happened after the cross (shared by notebooks 09 and 16) --------------------------------

# Goal-label fixes found in notebooks/06_goal_counts.py: own goal on the attacker's shot, label on the assist.
GOAL_FIXES = {(2016236, "8_179"), (1925299, "8_790")}


def possessions(match_ids: list[int]) -> pl.DataFrame:
    """All player possessions of these matches: match_id, event_id, player_id, p_team, p_period, frame_start,
    frame_end, end_type, game_interruption_after, is_gk."""
    poss, roles = [], []
    for mid in match_ids:
        ev = load_events(mid).filter(pl.col("event_type") == "player_possession")
        poss.append(ev.select(
            pl.lit(mid).alias("match_id"), "event_id", "player_id", pl.col("team_id").alias("p_team"), pl.col("period").alias("p_period"),
            "frame_start", "frame_end", "end_type", "game_interruption_after",
        ))
        roles.append(load_players(mid).select(pl.lit(mid).alias("match_id"), "player_id", (pl.col("role") == "GK").alias("is_gk")))
    return pl.concat(poss).join(pl.concat(roles), on=["match_id", "player_id"], how="left")


def shot_possessions(poss: pl.DataFrame, xg: pl.DataFrame) -> pl.DataFrame:
    """Possessions that end in a shot, with goal (incl. GOAL_FIXES) and the held-out xG.

    `xg`: match_id, shot_id, xg_heldout, header (from shots_xg.parquet).
    """
    return (
        poss.filter(pl.col("end_type") == "shot")
        .with_columns(
            (pl.col("game_interruption_after").is_in(["goal_for", "goal_against"]).fill_null(False)
             | pl.struct("match_id", "event_id").map_elements(lambda r: (r["match_id"], r["event_id"]) in GOAL_FIXES, return_dtype=pl.Boolean)
             ).alias("goal"))
        .join(xg, left_on=["match_id", "event_id"], right_on=["match_id", "shot_id"], how="left")
    )


def next_touch(rows: pl.DataFrame, poss: pl.DataFrame, within_s: float = 5.0, key: str = "run_id", who: str = "runner_id") -> pl.DataFrame:
    """Who has the first possession starting within `within_s` after the cross frame t_d: 'the runner' (`who`),
    'another attacker', 'goalkeeper' or 'a defender'. `rows`: match_id, key, who, team_id, period, t_d.
    Rows with no possession in the window are absent."""
    return (
        rows.select("match_id", key, pl.col(who).alias("_who"), "team_id", "period", "t_d")  # `who` may be named player_id, as in poss
        .join(poss, on="match_id")
        .filter((pl.col("p_period") == pl.col("period")) & (pl.col("frame_start") > pl.col("t_d"))
                & (pl.col("frame_start") <= pl.col("t_d") + within_s * FPS))
        .sort("frame_start")
        .group_by("match_id", key).first()
        .select("match_id", key, pl.when(pl.col("player_id") == pl.col("_who")).then(pl.lit("the runner"))
                .when(pl.col("p_team") == pl.col("team_id")).then(pl.lit("another attacker"))
                .when(pl.col("is_gk")).then(pl.lit("goalkeeper"))
                .otherwise(pl.lit("a defender")).alias("next_touch"))
    )


def player_shot(rows: pl.DataFrame, shots: pl.DataFrame, within_s: float = 3.0, key: str = "run_id", who: str = "runner_id") -> pl.DataFrame:
    """The player's own shot: his first possession starting within `within_s` after t_d that ends in a shot
    (runner_shot, runner_xg, runner_goal, runner_header). `shots` from `shot_possessions`. Rows without one are absent."""
    return (
        rows.select("match_id", key, pl.col(who).alias("_who"), "t_d")
        .join(shots, left_on=["match_id", "_who"], right_on=["match_id", "player_id"])
        .filter((pl.col("frame_start") > pl.col("t_d")) & (pl.col("frame_start") <= pl.col("t_d") + within_s * FPS))
        .sort("frame_start").group_by("match_id", key).first()
        .select("match_id", key, pl.lit(True).alias("runner_shot"), pl.col("xg_heldout").alias("runner_xg"),
                pl.col("goal").alias("runner_goal"), pl.col("header").alias("runner_header"))
    )
