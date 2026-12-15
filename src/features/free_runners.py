"""Free runners a second before the cross (FR1-FR9 in notes/crosses_definitions.md).

Each cross is judged from the picture at T = t_d - 1 s, what a defender could see while he could still act:
which attackers are running into the box (FR2), whether each has a goal-side defender within R (FR3), and
for those who do not, which defender could most easily have picked him up from the path he was already on
(FR5-FR6). Only tracking up to T is used to decide; positions at the cross only say what happened.
These functions need only the cross frames (possession_id, t_d, team_id, period, carrier_id) plus tracking,
players and match metadata, in broadcast coordinates.
"""
import itertools

import numpy as np
import polars as pl

from src.data.loading import FPS
from src.features.crosses import _hypot, attack_sign_expr
from src.features.priority import RADIUS_M, box_candidates
from src.models.logistic import fit_logistic, predict_logistic
from src.models.xg import goal_angle

BEFORE_S = 1.0  # FR1: the moment, a second before the cross
ZONE_M = 7.0  # FR2: in or within 7 m of the penalty area (5 m before 15 Dec; see crosses_definitions.md)
RUN_SPEED = 2.0  # FR2: m/s; slower = standing
SPEED_WINDOW, CLOSING_WINDOW = 3, 5  # frames (0.3 s, 0.5 s), as H1
MOVABLE_GOAL_M, MARKER_M = 30.0, 5.0  # FR5 (as AO1)
AHEAD_S = 1.0  # momentum point and heading: 1 s ahead, to the cross
MAN_M = 8.0  # DS6: his man = nearest attacker he is goal-side of, within 8 m
MAX_COMBOS = 500_000  # DS5: coordinated plan skipped above this


def lens_nearest(m: np.ndarray, a: np.ndarray, g: np.ndarray, radius: float) -> tuple[np.ndarray, np.ndarray]:
    """Nearest point to each m of the goal-side lens of attacker a, and its distance (0 inside the lens).

    The lens is where a defender covers a: within `radius` of a and closer than a to the goal centre g (D6).
    m, a, g: arrays of shape (n, 2). Returns (dist (n,), point (n, 2)).
    """
    m, a, g = (np.atleast_2d(np.asarray(v, dtype=float)) for v in (m, a, g))
    m, a, g = np.broadcast_arrays(m, a, g)
    r_g = np.linalg.norm(a - g, axis=1)
    cands, valid = [m], [(np.linalg.norm(m - a, axis=1) <= radius + 1e-9) & (np.linalg.norm(m - g, axis=1) <= r_g + 1e-9)]

    def unit(v: np.ndarray) -> np.ndarray:
        n = np.linalg.norm(v, axis=1, keepdims=True)
        return np.divide(v, n, out=np.zeros_like(v), where=n > 0)

    c1 = a + radius * unit(m - a)  # nearest point of the disc around a
    cands.append(c1)
    valid.append(np.linalg.norm(c1 - g, axis=1) <= r_g + 1e-9)
    c2 = g + r_g[:, None] * unit(m - g)  # nearest point of the goal-side disc
    cands.append(c2)
    valid.append(np.linalg.norm(c2 - a, axis=1) <= radius + 1e-9)
    # corners: intersections of the two circles (centres |a - g| = r_g apart)
    with np.errstate(divide="ignore", invalid="ignore"):
        along = radius**2 / (2 * r_g)
        h = np.sqrt(np.clip(radius**2 - along**2, 0, None))
    u = unit(g - a)
    perp = np.c_[-u[:, 1], u[:, 0]]
    base = a + np.nan_to_num(along)[:, None] * u
    corners_ok = (radius < 2 * r_g) & (r_g > 0)
    for s in (1.0, -1.0):
        cands.append(base + s * np.nan_to_num(h)[:, None] * perp)
        valid.append(corners_ok)
    d = np.stack([np.where(v, np.linalg.norm(m - c, axis=1), np.inf) for c, v in zip(cands, valid)])
    best = np.argmin(d, axis=0)
    pts = np.stack(cands)[best, np.arange(len(m))]
    dist = d[best, np.arange(len(m))]
    dist = np.where(r_g > 0, dist, np.linalg.norm(m - a, axis=1))  # attacker on the goal centre: the lens is a point
    pts = np.where((r_g > 0)[:, None], pts, a)
    return dist, pts


def positions_at(rows: pl.DataFrame, tracking: pl.DataFrame, who: str, offset: int, pre: str, frame_col: str = "t_d") -> pl.DataFrame:
    """Join the tracking position of `who` at frame `frame_col` + offset as {pre}x, {pre}y, {pre}det (null if absent)."""
    pos = tracking.select((pl.col("frame") - offset).alias(frame_col), pl.col("player_id").alias(who), pl.col("x").alias(f"{pre}x"),
                          pl.col("y").alias(f"{pre}y"), pl.col("is_detected").alias(f"{pre}det"))
    return rows.join(pos, on=[frame_col, who], how="left")


def moment(crosses: pl.DataFrame, before_s: float = BEFORE_S) -> pl.DataFrame:
    """FR1: the cross frames moved to T = t_d - before_s (column t_d now holds T; t_cross keeps the cross frame)."""
    return crosses.with_columns(pl.col("t_d").alias("t_cross"), (pl.col("t_d") - round(before_s * FPS)).alias("t_d"))


def attackers_at(crosses_t: pl.DataFrame, tracking: pl.DataFrame, players: pl.DataFrame, meta: dict,
                 zone: float = ZONE_M, run_speed: float = RUN_SPEED) -> pl.DataFrame:
    """FR2: outfield attackers other than the crosser in or within `zone` of the box at T, with their movement.

    `crosses_t` comes from `moment`. Returns the `box_candidates` columns (positions at T) plus t_cross, goal_x,
    velocity vx, vy and speed over the 0.3 s before T, closing speed on goal over the 0.5 s before T, and is_runner
    (speed >= run_speed and not moving away from goal; false when the earlier positions are missing).
    """
    half = meta["pitch_length"] / 2
    a = box_candidates(crosses_t, tracking, players, meta, margin=zone)
    a = positions_at(positions_at(a, tracking, "player_id", -SPEED_WINDOW, "v"), tracking, "player_id", -CLOSING_WINDOW, "c")
    dt_v, dt_c = SPEED_WINDOW / FPS, CLOSING_WINDOW / FPS

    def dgoal(px: str, py: str) -> pl.Expr:
        return ((pl.col("goal_x") - pl.col(px)) ** 2 + pl.col(py) ** 2).sqrt()

    a = a.with_columns((attack_sign_expr(meta) * half).alias("goal_x")).with_columns(
        ((pl.col("x") - pl.col("vx")) / dt_v).alias("vel_x"),
        ((pl.col("y") - pl.col("vy")) / dt_v).alias("vel_y"),
        (_hypot("x", "y", "vx", "vy") / dt_v).alias("speed"),
        ((dgoal("cx", "cy") - dgoal("x", "y")) / dt_c).alias("closing_speed"),
    )
    return (
        a.with_columns(((pl.col("speed") >= run_speed) & (pl.col("closing_speed") >= 0)).fill_null(False).alias("is_runner"))
        .join(crosses_t.select("possession_id", "t_cross"), on="possession_id")
        .drop("vx", "vy", "vdet", "cx", "cy", "cdet")
        .rename({"vel_x": "vx", "vel_y": "vy"})
    )


def status(gs_d: pl.Expr, near_d: pl.Expr, radius: float = RADIUS_M) -> pl.Expr:
    """FR3: 'marked' (goal-side outfield defender within radius), 'wrong side' (one within radius, none goal-side), 'free'."""
    inf = float("inf")
    return (pl.when(gs_d.fill_null(inf) <= radius).then(pl.lit("marked"))
            .when(near_d.fill_null(inf) <= radius).then(pl.lit("wrong side"))
            .otherwise(pl.lit("free")))


def at_cross(rows: pl.DataFrame, tracking: pl.DataFrame) -> pl.DataFrame:
    """FR4: the same attackers at the cross frame, as rows for `candidate_defender_pairs` (t_d = cross frame, x, y)."""
    r = rows.select("possession_id", "player_id", pl.col("t_cross").alias("t_d"), "team_id", "period")
    return positions_at(r, tracking, "player_id", 0, "").rename({"det": "is_detected"})


def defenders_at(crosses_t: pl.DataFrame, tracking: pl.DataFrame, players: pl.DataFrame, meta: dict) -> pl.DataFrame:
    """Outfield defenders at T with their momentum point 1 s ahead (FR5) and their position at the cross.

    Columns: possession_id, def_id, x, y, det (at T), px, py, pdet (T - 0.3 s), mx, my (momentum point), nx, ny, ndet
    (at the cross; used only to calibrate the reach), dgoal (to the goal centre at T), marker (nearest to the crosser
    at T, within 5 m), movable (tracked at T - 0.3 s and T, within 30 m of goal, not the marker).
    """
    half = meta["pitch_length"] / 2
    defs = players.filter(pl.col("role") != "GK").select(pl.col("player_id").alias("def_id"), pl.col("team_id").alias("dteam"))
    d = (crosses_t.select("possession_id", "t_d", "t_cross", "team_id", "period", "carrier_id")
         .with_columns((attack_sign_expr(meta) * half).alias("goal_x"))
         .join(defs, how="cross").filter(pl.col("dteam") != pl.col("team_id")))
    d = positions_at(d, tracking, "def_id", 0, "")
    d = positions_at(d, tracking, "def_id", -SPEED_WINDOW, "p")
    d = positions_at(d, tracking, "carrier_id", 0, "c")
    d = positions_at(d, tracking, "def_id", 0, "n", frame_col="t_cross")
    k = AHEAD_S / (SPEED_WINDOW / FPS)
    d = d.with_columns(
        (pl.col("x") + (pl.col("x") - pl.col("px")) * k).alias("mx"),
        (pl.col("y") + (pl.col("y") - pl.col("py")) * k).alias("my"),
        ((pl.col("x") - pl.col("goal_x")) ** 2 + pl.col("y") ** 2).sqrt().alias("dgoal"),
        _hypot("x", "y", "cx", "cy").alias("dcrosser"),
    )
    d = d.with_columns(
        ((pl.col("dcrosser") == pl.col("dcrosser").min().over("possession_id")) & (pl.col("dcrosser") <= MARKER_M))
        .fill_null(False).alias("marker"))
    return d.with_columns(
        (pl.col("mx").is_not_null() & (pl.col("dgoal") <= MOVABLE_GOAL_M) & ~pl.col("marker")).alias("movable")
    ).select("possession_id", "def_id", "goal_x", "x", "y", "det", "px", "py", "pdet", "mx", "my", "nx", "ny", "ndet",
             "dgoal", "marker", "movable")


def momentum_deviation(defenders: pl.DataFrame) -> np.ndarray:
    """AO3 calibration: distance from each defender's momentum point to where he was 1 s later, for defenders
    detected at T - 0.3 s, T and the cross and within 30 m of goal at T (no outcome is used)."""
    ok = defenders.filter(pl.col("pdet").fill_null(False) & pl.col("det").fill_null(False) & pl.col("ndet").fill_null(False)
                          & (pl.col("dgoal") <= MOVABLE_GOAL_M))
    return np.hypot((ok["nx"] - ok["mx"]).to_numpy(), (ok["ny"] - ok["my"]).to_numpy())


def best_placed(runners: pl.DataFrame, defenders: pl.DataFrame, marks: pl.DataFrame, reach: float,
                radius: float = RADIUS_M) -> pl.DataFrame:
    """FR5-FR6: for each unmarked runner, the movable defender with the smallest course change to get goal-side
    within `radius` of where the runner was heading, and the instruction.

    runners: possession_id, player_id, x, y, vx, vy, goal_x (at T). defenders: from `defenders_at`.
    marks: possession_id, def_id, player_id, standing: the attackers each defender marks at T (goal-side within R).
    Returns one row per runner: def_id (null if no movable defender), shift (course change, m), spot_x, spot_y,
    reachable (shift <= reach), instruction, leave_man.
    """
    key = ["possession_id", "player_id"]
    pairs = runners.select(key + ["x", "y", "vx", "vy", "goal_x"]).join(
        defenders.filter(pl.col("movable")).select("possession_id", "def_id", pl.col("x").alias("dx"), pl.col("y").alias("dy"), "mx", "my"),
        on="possession_id")
    if pairs.height:
        head = pairs.select(pl.col("x") + pl.col("vx") * AHEAD_S, pl.col("y") + pl.col("vy") * AHEAD_S).to_numpy()
        goal = np.c_[pairs["goal_x"].to_numpy(), np.zeros(pairs.height)]
        shift, spot = lens_nearest(pairs.select("mx", "my").to_numpy(), head, goal, radius)
    else:
        shift, spot = np.zeros(0), np.zeros((0, 2))
    pairs = pairs.with_columns(pl.Series("shift", shift), pl.Series("spot_x", spot[:, 0]), pl.Series("spot_y", spot[:, 1])).with_columns(
        _hypot("x", "y", "dx", "dy").alias("d_now"),
        (((pl.col("dx") - pl.col("goal_x")) ** 2 + pl.col("dy") ** 2).sqrt()
         < ((pl.col("x") - pl.col("goal_x")) ** 2 + pl.col("y") ** 2).sqrt()).alias("gs_now"),
    )
    best = pairs.sort(key + ["shift", "def_id"]).group_by(key, maintain_order=True).first()
    leave = (marks.filter(pl.col("standing")).rename({"player_id": "marked_id"})
             .join(best.select(key + ["def_id"]), on=["possession_id", "def_id"])
             .filter(pl.col("marked_id") != pl.col("player_id"))
             .select(key).unique().with_columns(pl.lit(True).alias("leave_man")))
    out = (runners.select(key).join(best.select(key + ["def_id", "shift", "spot_x", "spot_y", "d_now", "gs_now"]), on=key, how="left")
           .join(leave, on=key, how="left"))
    return out.with_columns(
        (pl.col("shift") <= reach).fill_null(False).alias("reachable"),
        pl.col("leave_man").fill_null(False),
    ).with_columns(
        pl.when(~pl.col("reachable")).then(pl.lit("nobody could reach him"))
        .when((pl.col("d_now") <= radius) & ~pl.col("gs_now")).then(pl.lit("get goal-side"))
        .otherwise(pl.lit("pick him up")).alias("instruction")
    ).drop("d_now", "gs_now")



def his_man(pairs: pl.DataFrame, within: float = MAN_M) -> pl.DataFrame:
    """DS6: each defender's man at T, the nearest attacker he is goal-side of within `within` m.

    pairs: possession_id, player_id, def_id, dist, goal_side (`candidate_defender_pairs` at T).
    Returns possession_id, def_id, man_id, man_d (defenders with no such attacker are absent).
    """
    return (pairs.filter(pl.col("goal_side") & (pl.col("dist") <= within))
            .sort(["possession_id", "def_id", "dist", "player_id"])
            .group_by("possession_id", "def_id", maintain_order=True).first()
            .select("possession_id", "def_id", pl.col("player_id").alias("man_id"), pl.col("dist").alias("man_d")))


def spot_xg(px: np.ndarray, py: np.ndarray, half: np.ndarray, groups: np.ndarray, shots: pl.DataFrame) -> np.ndarray:
    """DS4 (as AO2): geometry-only xG (distance, angle) at points (px, py) in the attacking frame, goal at x = half.

    Fitted for each match on the other matches' shots (match_id, dist, angle, goal); points behind the goal line
    are moved to 0.5 m in front of it.
    """
    out = np.empty(len(px))
    for g in np.unique(groups):
        sh = shots.filter(pl.col("match_id") != g)
        w = fit_logistic(sh.select("dist", "angle").to_numpy(), sh["goal"].to_numpy().astype(float), 1.0)
        te = groups == g
        x = np.minimum(px[te], half[te] - 0.5)
        out[te] = predict_logistic(w, np.c_[np.hypot(half[te] - x, py[te]), goal_angle(x, py[te], half[te])])
    return out


def best_plans(danger: np.ndarray, other_cover: np.ndarray, stay_cover: np.ndarray, shift: np.ndarray, rho: float) -> dict:
    """DS5 (AO5 and AO9, restored from commit 9d04623): uncovered danger for the stay (carry on), best single-change,
    best coordinated and independent plans of one cross.

    danger (n_att,); other_cover (n_att,) attackers covered by defenders who stay anyway; stay_cover (n_def, n_att)
    whom each movable defender covers if he stays (carries on); shift (n_def, n_att) course change needed to cover
    that attacker (inf if impossible). A defender either stays or moves to cover one reachable attacker he does not
    already cover. Ties: fewer moves, then smaller total shift. The coordinated plan is None when there are more
    than MAX_COMBOS plans. Returns U_actual (stay), U_single, U_coord, U_indep and the moves of each plan as
    (defender index, attacker index, shift).
    """
    n_def, n_att = stay_cover.shape
    options = [[None] + [j for j in range(n_att) if shift[i, j] <= rho and not stay_cover[i, j]] for i in range(n_def)]

    def uncovered(plan: tuple) -> float:
        cov = other_cover.copy()
        for i, j in enumerate(plan):
            if j is None:
                cov |= stay_cover[i]
            else:
                cov[j] = True
        return float(danger[~cov].sum())

    def key(plan: tuple) -> tuple:
        moves = [(i, j) for i, j in enumerate(plan) if j is not None]
        return (round(uncovered(plan), 12), len(moves), sum(shift[i, j] for i, j in moves))

    stay = tuple([None] * n_def)
    singles = [stay] + [tuple(j if k == i else None for k in range(n_def)) for i in range(n_def) for j in options[i][1:]]
    single = min(singles, key=key)
    n_combos = int(np.prod([len(o) for o in options])) if n_def else 1
    coord = (min(itertools.product(*options), key=key) if n_def else stay) if n_combos <= MAX_COMBOS else None
    own = []
    for i in range(n_def):  # each defender's own best single change, ties -> stay, then smaller shift
        best = min(options[i], key=lambda j: (round(uncovered(tuple(j if k == i else None for k in range(n_def))), 12),
                                              j is not None, 0.0 if j is None else shift[i, j]))
        own.append(best)
    indep = tuple(own)

    def moves(plan: tuple | None) -> list[tuple[int, int, float]] | None:
        return None if plan is None else [(i, j, float(shift[i, j])) for i, j in enumerate(plan) if j is not None]

    return {
        "U_actual": uncovered(stay), "U_single": uncovered(single), "U_coord": None if coord is None else uncovered(coord),
        "U_indep": uncovered(indep), "moves_single": moves(single), "moves_coord": moves(coord), "moves_indep": moves(indep),
        "n_combos": n_combos,
    }
