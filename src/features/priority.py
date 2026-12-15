"""Priority check at the moment of the cross (PC1-PC12 in notes/crosses_definitions.md).

Rule being checked: the attacker most likely to be picked out should have a goal-side outfield
defender within R (default 4 m) at the delivery frame t_d. These functions need only the cross
frames (possession_id, t_d, team_id, period, carrier_id) plus tracking, players and match metadata.
"""
import polars as pl

from src.features.crosses import BOX_DEPTH, BOX_HALF_WIDTH, _hypot, attack_sign_expr

NEAR_BOX_M = 2.0  # PC2: in or within 2 m of the penalty area
RADIUS_M = 4.0  # PC5: covered = goal-side outfield defender within R
NOBODY_NEAR_M = 10.0  # PC7.1: no defender within 10 m


def box_candidates(
    crosses: pl.DataFrame, tracking: pl.DataFrame, players: pl.DataFrame, meta: dict, margin: float = NEAR_BOX_M
) -> pl.DataFrame:
    """PC2: outfield attackers other than the crosser, in or within `margin` of the penalty area at t_d.

    `crosses` needs possession_id, t_d, team_id, period, carrier_id. Returns one row per
    (possession_id, player_id) with broadcast (x, y), attacking-frame (x_att, y_att) and is_detected.
    """
    half = meta["pitch_length"] / 2
    outfield = players.filter(pl.col("role") != "GK").select("player_id", pl.col("team_id").alias("pteam"))
    return (
        crosses.select("possession_id", "t_d", "team_id", "period", "carrier_id")
        .with_columns(attack_sign_expr(meta).alias("sign"))
        .join(tracking.select(pl.col("frame").alias("t_d"), "player_id", "x", "y", "is_detected"), on="t_d")
        .join(outfield, on="player_id")
        .filter((pl.col("pteam") == pl.col("team_id")) & (pl.col("player_id") != pl.col("carrier_id")))
        .with_columns((pl.col("x") * pl.col("sign")).alias("x_att"), (pl.col("y") * pl.col("sign")).alias("y_att"))
        .filter(
            (pl.col("x_att") >= half - BOX_DEPTH - margin)
            & (pl.col("x_att") <= half + margin)
            & (pl.col("y_att").abs() <= BOX_HALF_WIDTH + margin)
        )
        .select("possession_id", "player_id", "t_d", "team_id", "period", "carrier_id", "x", "y", "x_att", "y_att", "is_detected")
    )


def target_labels(events: pl.DataFrame, s_runs: pl.DataFrame, possession_ids: pl.Series) -> pl.DataFrame:
    """PC2 labels: per (possession_id, player_id), `targeted` from passing_option events and cross_receiver runs, and
    `run_tag` (a SkillCorner cross_receiver run). `s_runs` holds this match's runs (possession_id, runner_id, targeted)."""
    po = events.filter((pl.col("event_type") == "passing_option") & pl.col("associated_player_possession_event_id").is_in(possession_ids.implode()))
    return pl.concat([
        po.select(pl.col("associated_player_possession_event_id").alias("possession_id"), "player_id", "targeted", pl.lit(False).alias("run_tag")),
        s_runs.select("possession_id", pl.col("runner_id").alias("player_id"), "targeted", pl.lit(True).alias("run_tag")),
    ]).group_by("possession_id", "player_id").agg(pl.col("targeted").fill_null(False).any(), pl.col("run_tag").any())


def candidate_defender_pairs(cands: pl.DataFrame, tracking: pl.DataFrame, players: pl.DataFrame, meta: dict) -> pl.DataFrame:
    """Every candidate x every outfield defender (GK excluded) at t_d: distance and goal-side flag (D6).

    Goal-side = the defender is closer than the attacker to the centre of the goal the attacker attacks.
    """
    half = meta["pitch_length"] / 2
    defenders = players.filter(pl.col("role") != "GK").select(pl.col("player_id").alias("def_id"), pl.col("team_id").alias("dteam"))
    pos = tracking.select(
        pl.col("frame").alias("t_d"), pl.col("player_id").alias("def_id"), pl.col("x").alias("dx"), pl.col("y").alias("dy"),
        pl.col("is_detected").alias("def_det"),
    )
    goal_x = attack_sign_expr(meta) * half
    return (
        cands.select("possession_id", "player_id", "t_d", "team_id", "period", "x", "y")
        .join(pos, on="t_d")
        .join(defenders, on="def_id")
        .filter(pl.col("dteam") != pl.col("team_id"))
        .with_columns(goal_x.alias("goal_x"))
        .with_columns(
            _hypot("x", "y", "dx", "dy").alias("dist"),
            (
                ((pl.col("dx") - pl.col("goal_x")) ** 2 + pl.col("dy") ** 2).sqrt()
                < ((pl.col("x") - pl.col("goal_x")) ** 2 + pl.col("y") ** 2).sqrt()
            ).alias("goal_side"),
        )
        .select("possession_id", "player_id", "def_id", "dx", "dy", "dist", "goal_side", "def_det")
    )


def candidate_coverage(pairs: pl.DataFrame) -> pl.DataFrame:
    """Per candidate: nearest goal-side defender distance (gs_d, null if none), nearest defender on any side
    (near_id, near_d) and whether his 3 nearest defenders are detected (near3_det)."""
    near = (
        pairs.sort("possession_id", "player_id", "dist")
        .group_by("possession_id", "player_id", maintain_order=True)
        .agg(
            pl.col("def_id").first().alias("near_id"),
            pl.col("dist").first().alias("near_d"),
            pl.col("def_det").head(3).all().alias("near3_det"),
        )
    )
    gs = pairs.filter(pl.col("goal_side")).group_by("possession_id", "player_id").agg(pl.col("dist").min().alias("gs_d"))
    return near.join(gs, on=["possession_id", "player_id"], how="left")


def is_covered(gs_d: pl.Expr, radius: float = RADIUS_M) -> pl.Expr:
    """PC5: a goal-side outfield defender within `radius` (no goal-side defender = not covered)."""
    return gs_d.fill_null(float("inf")) <= radius


def diagnose(top: pl.DataFrame, pairs: pl.DataFrame, radius: float = RADIUS_M, nobody_m: float = NOBODY_NEAR_M) -> pl.DataFrame:
    """PC7 for the top threat of each cross: why was he not covered?

    `top` needs possession_id, player_id (the top threat), near_id and near_d (from `candidate_coverage`).
    First rule that applies: 'no defender near' (nobody within `nobody_m`); 'covering a lower threat'
    (the defender nearest the top threat is goal-side within `radius` of another candidate);
    'covering space' otherwise. Only meaningful where the rule is broken.
    """
    busy = (
        pairs.filter(pl.col("goal_side") & (pl.col("dist") <= radius))
        .join(top.select("possession_id", pl.col("player_id").alias("top_id"), pl.col("near_id").alias("def_id")),
              on=["possession_id", "def_id"])
        .filter(pl.col("player_id") != pl.col("top_id"))
        .select("possession_id", pl.lit(True).alias("_busy"))
        .unique()
    )
    return (
        top.select("possession_id", "near_d")
        .join(busy, on="possession_id", how="left")
        .select(
            "possession_id",
            pl.when(pl.col("near_d").is_null() | (pl.col("near_d") > nobody_m)).then(pl.lit("no defender near"))
            .when(pl.col("_busy").fill_null(False)).then(pl.lit("covering a lower threat"))
            .otherwise(pl.lit("covering space"))
            .alias("diagnosis"),
        )
    )
