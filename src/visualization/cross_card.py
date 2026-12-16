"""Runner card (figure 2): one cross as a defender could see it a second before the ball was played (FR1-FR7)."""
import textwrap
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import polars as pl
from matplotlib.colors import to_rgba
from matplotlib.patches import Polygon
from mplsoccer import VerticalPitch

from src.data.loading import FPS, load_ball, load_events, load_match_meta, load_players, load_tracking
from src.features.crosses import attack_sign_expr
from src.features.free_runners import AHEAD_S, SPEED_WINDOW
from src.features.priority import RADIUS_M

ATT, DEF, INK, INK_2, ZONE = "#257de0", "#f47230", "#191919", "#666666", "#d9d9d9"
BALL_MAX_S = 2.5
FIG_H = 5.6
TOUCH = {"the runner": "his first touch won the ball", "a defender": "a defender got the first touch",
         "another attacker": "a team-mate got the first touch", "goalkeeper": "the goalkeeper got the first touch",
         "nobody within 5 s": "nobody touched it within 5 s"}


def lens_polygon(a: np.ndarray, g: np.ndarray, radius: float = RADIUS_M, n: int = 720) -> np.ndarray:
    """Outline of the goal-side zone of an attacker at `a` (goal centre `g`): within `radius` of him and closer to goal."""
    da = float(np.hypot(*(a - g)))
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    c1 = a + radius * np.c_[np.cos(th), np.sin(th)]
    c1 = c1[np.hypot(*(c1 - g).T) <= da]
    th2 = np.linspace(0, 2 * np.pi, n * 8, endpoint=False)
    c2 = g + da * np.c_[np.cos(th2), np.sin(th2)]
    c2 = c2[np.hypot(*(c2 - a).T) <= radius]
    pts = np.vstack([c1, c2])
    c = pts.mean(axis=0)
    return pts[np.argsort(np.arctan2(pts[:, 1] - c[1], pts[:, 0] - c[0]))]  # the zone is convex


def runner_card(r: dict, path: Path, note: str = "", threat: dict | None = None, men: dict | None = None, extra: str = "",
                own_man: int | None = None, cones: list[dict] | None = None) -> None:
    """Draw one unmarked runner a second before the cross (attacking frame, goal at the top).

    `r` is a row of free_runners_review.parquet (step 16). Arrows: where each player was heading (1 s at his speed
    over the previous 0.3 s). Shaded: the goal-side 4 m zone around where the runner was heading. Black arrow: the
    best-placed defender to the nearest point of that zone. Hollow markers: positions at the cross; dotted: the ball.
    Optional (step 17): `threat` {player_id: chance of being picked out, read at T} labels the attackers (top one bold);
    `men` {def_id: man_id} draws a grey line from each defender to his man; `extra` is a text block before the legend;
    `own_man` (the named defender's man, if he leaves him) is drawn on top with his name. `cones` (step 19): where a
    defender's head pointed, each {x, y, ux, uy, ls, label} in pitch coordinates, drawn as a 30-degree, 7 m wedge.
    """
    mid, t0, tc = r["match_id"], r["t_d"], r["t_cross"]
    meta, players = load_match_meta(mid), load_players(mid)
    names = {p["id"]: p["short_name"] for p in meta["players"]}
    sign = pl.DataFrame({"team_id": [r["team_id"]], "period": [r["period"]]}).select(attack_sign_expr(meta)).item()
    trk = (load_tracking(mid).filter(pl.col("frame").is_in([t0 - SPEED_WINDOW, t0, tc]))
           .join(players.select("player_id", "team_id", "role"), on="player_id"))
    now = (trk.filter(pl.col("frame") == t0)
           .join(trk.filter(pl.col("frame") == t0 - SPEED_WINDOW).select("player_id", pl.col("x").alias("px"), pl.col("y").alias("py")),
                 on="player_id", how="left")
           .with_columns(((pl.col("x") - pl.col("px")) * (AHEAD_S * FPS / SPEED_WINDOW) + pl.col("x")).alias("hx"),
                         ((pl.col("y") - pl.col("py")) * (AHEAD_S * FPS / SPEED_WINDOW) + pl.col("y")).alias("hy")))
    at_cross = trk.filter(pl.col("frame") == tc)
    nxt = load_events(mid).filter((pl.col("event_type") == "player_possession") & (pl.col("frame_start") > tc))["frame_start"].min()
    t_end = min(nxt or tc + int(BALL_MAX_S * FPS), tc + int(BALL_MAX_S * FPS))
    ball = load_ball(mid).filter(pl.col("frame").is_between(tc, t_end))
    runner, defender = r["player_id"], r["def_id"]

    def xy(x, y):  # pitch (x, y) in broadcast coordinates -> axes (horizontal, vertical), goal at the top
        return np.asarray(y) * sign, np.asarray(x) * sign

    fig_h = FIG_H + (1.0 if extra else 0.0)
    fig = plt.figure(figsize=(12, fig_h))
    ax = fig.add_axes([0.0, 0.0, 0.55, 1.0])
    pitch = VerticalPitch(pitch_type="skillcorner", pitch_length=meta["pitch_length"], pitch_width=meta["pitch_width"], half=True,
                          pad_bottom=-14, line_color="#c8c8c8", line_zorder=1)
    pitch.draw(ax=ax)
    side = {}  # name labels go on the side away from the other highlighted player
    if defender is not None:
        flip = -1 if ax.xaxis_inverted() else 1  # VerticalPitch draws the attackers' left on the left
        h = {q["player_id"]: q["y"] * sign * flip for q in now.filter(pl.col("player_id").is_in([runner, defender])).iter_rows(named=True)}
        if len(h) == 2:
            side = {runner: -1 if h[runner] < h[defender] else 1, defender: 1 if h[runner] < h[defender] else -1}
    head = np.array([r["x"] + r["vx"] * AHEAD_S, r["y"] + r["vy"] * AHEAD_S])
    lens = lens_polygon(head, np.array([r["goal_x"], 0.0]))
    ax.add_patch(Polygon(np.c_[xy(lens[:, 0], lens[:, 1])], closed=True, fc=ZONE, ec=INK_2, lw=0.8, ls="--", zorder=2))
    for q in at_cross.iter_rows(named=True):
        col = ATT if q["team_id"] == r["team_id"] else DEF
        ax.scatter(*xy(q["x"], q["y"]), s=45, facecolors="none", edgecolors=col, linewidths=1, alpha=0.7, zorder=3,
                   marker="s" if q["role"] == "GK" else "o")
    if ball.height:
        ax.plot(*xy(ball["x"], ball["y"]), color=INK_2, lw=1.2, ls=":", zorder=3)
    for q in now.iter_rows(named=True):
        col = ATT if q["team_id"] == r["team_id"] else DEF
        key = q["player_id"] in (runner, defender)
        if q["hx"] is not None and q["role"] != "GK":
            ax.annotate("", xy=xy(q["hx"], q["hy"]), xytext=xy(q["x"], q["y"]), zorder=4,
                        arrowprops=dict(arrowstyle="-|>,head_length=0.35,head_width=0.18", color=col, lw=1.6 if key else 1.1,
                                        alpha=1 if key else 0.6, shrinkA=0, shrinkB=0))
        ax.scatter(*xy(q["x"], q["y"]), s=170 if key else 90, color=col, edgecolors=INK if key else "white", linewidths=2 if key else 1,
                   marker="s" if q["role"] == "GK" else "o", zorder=5)
        if key:
            sd = side.get(q["player_id"], 1)
            ax.annotate(names.get(q["player_id"], "?"), xy(q["x"], q["y"]), xytext=(9 * sd, -4), textcoords="offset points",
                        ha="left" if sd > 0 else "right",
                        va="top", fontsize=9, color=INK, zorder=9, bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))
    pos = {q["player_id"]: (q["x"], q["y"]) for q in now.iter_rows(named=True)}
    for di, mi in (men or {}).items():
        if di in pos and mi in pos:
            ax.plot(*np.array([xy(*pos[di]), xy(*pos[mi])]).T, color=INK_2, lw=0.9, alpha=0.7, zorder=3)
    if own_man is not None and own_man in pos and own_man != runner:
        if defender in pos:
            ax.plot(*np.array([xy(*pos[defender]), xy(*pos[own_man])]).T, color=INK, lw=1.4, ls=(0, (2, 2)), zorder=9)
        ax.scatter(*xy(*pos[own_man]), s=120, color=ATT, edgecolors=INK, linewidths=1.5, zorder=10)
        ax.annotate(names.get(own_man, "?") + " (his man)", xy(*pos[own_man]), xytext=(0, -10), textcoords="offset points", ha="center",
                    va="top", fontsize=8.5, color=INK, zorder=10, bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.85))
    for c in cones or []:
        ang = np.arctan2(c["uy"], c["ux"]) + np.radians(np.linspace(-30, 30, 13))
        wx = np.r_[c["x"], c["x"] + 7 * np.cos(ang), c["x"]]
        wy = np.r_[c["y"], c["y"] + 7 * np.sin(ang), c["y"]]
        ax.add_patch(Polygon(np.c_[xy(wx, wy)], closed=True, fc=to_rgba(DEF, 0.15) if c["ls"] == "-" else "none", ec=DEF, lw=1.2,
                             ls=c["ls"], zorder=3))
        tip = xy(c["x"] + 7.6 * np.cos(ang[6]), c["y"] + 7.6 * np.sin(ang[6]))
        ax.annotate(c["label"], tip, ha="center", va="center", fontsize=7.5, color=INK_2, zorder=8,
                    bbox=dict(boxstyle="round,pad=0.1", fc="white", ec="none", alpha=0.8))
    if threat:
        top_id = max(threat, key=threat.get)
        for pid, p in threat.items():
            if pid in pos:
                ax.annotate(f"{p:.0%}", xy(*pos[pid]), xytext=(0, 8), textcoords="offset points", ha="center", va="bottom",
                            fontsize=8.5 if pid == top_id else 7.5, fontweight="bold" if pid == top_id else "normal", color=INK, zorder=8,
                            bbox=dict(boxstyle="round,pad=0.1", fc="white", ec="none", alpha=0.8))
    if defender is not None:
        d = now.filter(pl.col("player_id") == defender).row(0, named=True)
        ax.annotate("", xy=xy(r["spot_x"], r["spot_y"]), xytext=xy(d["x"], d["y"]), zorder=6,
                    arrowprops=dict(arrowstyle="-|>,head_length=0.5,head_width=0.25", color=INK, lw=1.8, shrinkA=6, shrinkB=0,
                                    ls="-" if r["reachable"] else (0, (3, 2))))
    cr = now.filter(pl.col("player_id") == r["carrier_id"])
    if cr.height:
        ax.scatter(*xy(cr["x"], cr["y"]), s=40, color="white", edgecolors=INK, linewidths=1, zorder=6)  # ball at the crosser's feet

    # Text panel
    tx = fig.add_axes([0.57, 0.02, 0.42, 0.96]); tx.axis("off")
    run, dn = r["runner"], r["best_placed_defender"]
    if r["gs_d"] is None:
        cover = "no defender is goal-side of him at all"
    else:
        cover = f"the nearest defender goal-side of him is {r['gs_d']:.1f} m away"
    if r["status"] == "wrong side":
        cover += f"; {names.get(r['near_id'], '?')} is {r['near_d']:.1f} m from him but not goal-side"
    if r["instruction"] == "get goal-side":
        do = f"get goal-side of {run}: you are within {RADIUS_M:.0f} m of him but not between him and the goal"
    else:
        do = f"pick up {run}: get goal-side, within {RADIUS_M:.0f} m of where he is heading"
    if not r["reachable"]:
        ease = None
    elif r["shift"] == 0:
        ease = f"{dn} was already heading there: no course change needed."
    else:
        ease = (f"From the path {dn} was already on (his orange arrow), that needs a course change of {r['shift']:.1f} m in a second. "
                f"Defenders made a bigger change than that in {1 - r['shift_pct']:.0%} of the last seconds before these crosses.")
    free_x = "still free" if not r["marked_x"] else "picked up"
    gs_x = "nobody goal-side" if r["gs_d_x"] is None else f"nearest goal-side defender {r['gs_d_x']:.1f} m"
    if r["targeted"]:
        follow = f"The cross picked him out and {TOUCH.get(r['next_touch'], r['next_touch'])}."
    else:
        follow = "The cross went elsewhere."
    if r["runner_shot"]:
        follow += (" He shot" if r["targeted"] else " He still shot within 3 s") + f" (xG {r['runner_xg']:.2f}): {'goal' if r['runner_goal'] else 'no goal'}."
    big = 1 - r["shift_pct"]
    how_often = "fewer than 1 in 100" if big < 0.01 else f"only {big:.0%}"
    blocks = [
        (f"A second before the cross, {run} is running in unmarked", 12.5, "bold", INK),
        (f"{r['crossing_team']} cross vs {r['defending_team']}, {r['time_end']}. The picture a second before the ball is played.", 9.5, "normal", INK_2),
        (f"{run} is running at {r['speed']:.1f} m/s and {cover}.", 10, "normal", INK),
        (f"Instruction for {dn} (black arrow): {do}" + (", even if that means leaving a man who is standing still." if r["leave_man"] else "."),
         10, "bold", INK) if r["reachable"] else
        (f"Nobody could reach him from here: he had to be picked up earlier, when the ball went wide.", 10, "bold", INK),
        (ease, 10, "normal", INK) if ease else
        (f"The best-placed defender, {dn} (dashed arrow), needed a {r['shift']:.1f} m change of course in a second; defenders made a "
         f"change that big in {how_often} of the last seconds before these crosses.", 10, "normal", INK),
        (f"What happened: at the cross {run} was {free_x} ({gs_x}). {follow}", 10, "normal", INK),
        ("Arrows: where each player was heading (1 s at his speed). Shaded: within 4 m of where the runner was heading and "
         "closer to goal, where a defender covers him. Hollow markers: positions at the cross; dotted: the ball after the cross.",
         8.5, "normal", INK_2),
    ]
    if extra:
        blocks.insert(-1, (extra, 10, "normal", INK))
    if threat or men:
        blocks.append(("Percentages: the chance the cross goes to him, as read a second before (largest in bold). "
                       "Grey lines: each defender to his man (the nearest attacker he is goal-side of, within 8 m).", 8.5, "normal", INK_2))
    if note:
        blocks.append((note, 8.5, "normal", INK_2))
    y = 0.98
    for text, size, weight, color in blocks:
        wrapped = textwrap.fill(text, width=int(60 * 10 / size))
        tx.text(0, y, wrapped, va="top", fontsize=size, fontweight=weight, color=color, transform=tx.transAxes, linespacing=1.3)
        y -= (wrapped.count("\n") + 1) * size * 1.3 * 1.15 / (0.96 * fig_h * 72) + 0.035
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
