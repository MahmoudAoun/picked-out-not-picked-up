"""Version 2 of the README figures (17 Dec), drawn next to version 1 for Mahmoud to compare; same data, new design.

Figure 2 (runner card): a legend under the pitch; full markers only (the picture a second before); the runner's and the
named defender's actual paths in the last second, ending in a hollow marker at the cross; a short text panel
(`text="short"`) or none (`text="none"`, 16:9, for the video). Figure 1: neutral greys for discovery / held-out so
blue and orange keep one meaning (attackers / defenders) across both figures; labels clear of the intervals; the
right panel's title states the finding; the still-free bar is the accent.
"""
import textwrap
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import polars as pl  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import FancyArrowPatch, Patch, Polygon  # noqa: E402
from mplsoccer import VerticalPitch  # noqa: E402

from src.data.loading import FPS, attack_sign, load_ball, load_events, load_match_meta, load_players, load_tracking  # noqa: E402
from src.features.free_runners import AHEAD_S, SPEED_WINDOW  # noqa: E402
from src.visualization.cross_card import ATT, DEF, INK, INK_2, TOUCH, ZONE, lens_polygon  # noqa: E402
from src.visualization.figures import GRID, _rates  # noqa: E402

LIGHT, DARK = "#c4c4c4", "#5c5c5c"


def _legend_handles() -> list:
    return [Line2D([], [], marker="o", ls="", ms=9, mfc=ATT, mec="white", label="attacker"),
            Line2D([], [], marker="o", ls="", ms=9, mfc=DEF, mec="white", label="defender"),
            Line2D([], [], marker="s", ls="", ms=8, mfc=DEF, mec="white", label="goalkeeper"),
            Line2D([], [], marker="o", ls="", ms=6, mfc="white", mec=INK, label="ball"),
            Line2D([], [], color=INK_2, lw=1.2, marker=">", ms=5, label="heading (next 1 s at his speed)"),
            Patch(fc=ZONE, ec=INK_2, ls="--", label="goal-side zone: within 4 m of where he is heading"),
            Line2D([], [], color=INK, lw=2, marker=">", ms=6, label="change of course the tool asks for"),
            Line2D([], [], color=ATT, lw=2.5, alpha=0.45, marker="o", mfc="white", mec=ATT, ms=7,
                   label="actual path to the cross (1 s later)")]


def runner_card_v2(r: dict, path: Path, text: str = "short", context: str = "", dpi: int = 200) -> None:
    """Runner card, version 2. `r` is a row of free_runners_review.parquet (step 16); `context` e.g. 'against a low block'."""
    mid, t0, tc = r["match_id"], r["t_d"], r["t_cross"]
    meta, players = load_match_meta(mid), load_players(mid)
    names = {p["id"]: p["short_name"] for p in meta["players"]}
    team = dict(players.select("player_id", "team_id").iter_rows())
    role = dict(players.select("player_id", "role").iter_rows())
    sign = attack_sign(meta, r["team_id"], r["period"])
    runner, defender = r["player_id"], r["def_id"]
    trk = load_tracking(mid).filter(pl.col("period") == r["period"]).filter(pl.col("frame").is_between(t0 - SPEED_WINDOW, tc))
    now = {q["player_id"]: (q["x"], q["y"]) for q in trk.filter(pl.col("frame") == t0).iter_rows(named=True)}
    prev = {q["player_id"]: (q["x"], q["y"]) for q in trk.filter(pl.col("frame") == t0 - SPEED_WINDOW).iter_rows(named=True)}
    nxt = load_events(mid).filter((pl.col("event_type") == "player_possession") & (pl.col("frame_start") > tc))["frame_start"].min()
    t_end = min(nxt or tc + 25, tc + 25)
    ball = load_ball(mid).filter(pl.col("frame").is_between(tc, t_end))

    def xy(x, y):
        return np.asarray(y) * sign, np.asarray(x) * sign

    if text == "none":
        fig = plt.figure(figsize=(12.8, 7.2))
        ax = fig.add_axes([0.03, 0.13, 0.94, 0.70])
    else:
        fig = plt.figure(figsize=(12, 6.2))
        ax = fig.add_axes([0.0, 0.14, 0.56, 0.84])
    pitch = VerticalPitch(pitch_type="skillcorner", pitch_length=meta["pitch_length"], pitch_width=meta["pitch_width"], half=True,
                          pad_bottom=-14, line_color="#cfcfcf", line_zorder=1)
    pitch.draw(ax=ax)
    flip = -1 if ax.xaxis_inverted() else 1

    head = np.array([r["x"] + r["vx"] * AHEAD_S, r["y"] + r["vy"] * AHEAD_S])
    lens = lens_polygon(head, np.array([r["goal_x"], 0.0]))
    ax.add_patch(Polygon(np.c_[xy(lens[:, 0], lens[:, 1])], closed=True, fc=ZONE, ec=INK_2, lw=0.9, ls="--", zorder=2))
    for pid in (runner, defender):  # what actually happened in the last second: the race
        p = trk.filter(pl.col("player_id") == pid).filter(pl.col("frame") >= t0).sort("frame")
        if p.height > 1:
            col = ATT if pid == runner else DEF
            ax.plot(*xy(p["x"], p["y"]), color=col, lw=3, alpha=0.45, solid_capstyle="round", zorder=3)
            ax.scatter(*xy(p["x"][-1], p["y"][-1]), s=110, facecolors="white", edgecolors=col, linewidths=2, zorder=5)
    if ball.height:
        ax.plot(*xy(ball["x"], ball["y"]), color=INK_2, lw=1.2, ls=":", zorder=3)
    for pid, (x, y) in now.items():
        if pid not in team:
            continue
        col = ATT if team[pid] == r["team_id"] else DEF
        key = pid in (runner, defender)
        if pid in prev and role.get(pid) != "GK":
            hx = x + (x - prev[pid][0]) * (AHEAD_S * FPS / SPEED_WINDOW)
            hy = y + (y - prev[pid][1]) * (AHEAD_S * FPS / SPEED_WINDOW)
            ax.add_patch(FancyArrowPatch(xy(x, y), xy(hx, hy), arrowstyle="-|>,head_length=5,head_width=3", color=col,
                                         lw=1.6 if key else 1.0, alpha=1 if key else 0.5, zorder=4, shrinkA=5, shrinkB=0))
        ax.scatter(*xy(x, y), s=190 if key else 95, color=col, edgecolors=INK if key else "white", linewidths=2 if key else 1,
                   marker="s" if role.get(pid) == "GK" else "o", zorder=6)
        if key:
            other = now.get(defender if pid == runner else runner)
            side = 1 if other is None or xy(x, y)[0] * flip >= xy(*other)[0] * flip else -1
            ax.annotate(names.get(pid, "?"), xy(x, y), xytext=(10 * side, -5), textcoords="offset points", ha="left" if side > 0 else "right",
                        va="top", fontsize=10, color=INK, zorder=9, bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))
    if defender in now:
        ax.add_patch(FancyArrowPatch(xy(*now[defender]), xy(r["spot_x"], r["spot_y"]), arrowstyle="-|>,head_length=8,head_width=5",
                                     color=INK, lw=2, zorder=7, shrinkA=7, shrinkB=0, ls="-" if r["reachable"] else (0, (4, 3))))
    if r["carrier_id"] in now:
        ax.scatter(*xy(*now[r["carrier_id"]]), s=40, color="white", edgecolors=INK, linewidths=1.2, zorder=8)

    run, dn = r["runner"], r["best_placed_defender"]
    title = f"A second before the cross, {run} runs in unmarked"
    sub = f"{r['crossing_team']} vs {r['defending_team']}, {r['time_end'][:5]}" + (f" · {context}" if context else "")
    gs = "nobody goal-side of him" if r["gs_d"] is None else f"nearest defender goal-side {r['gs_d']:.1f} m away"
    if r["reachable"] and r["instruction"] == "get goal-side":
        do = f"Instruction for {dn}: get goal-side of {run}; you are near him but on the wrong side ({r['shift']:.1f} m change of course)."
    elif r["reachable"]:
        do = f"Instruction for {dn}: pick up {run}, goal-side of him ({r['shift']:.1f} m change of course)."
    else:
        do = f"Nobody could reach him: he had to be picked up when the ball went wide."
    went = "Nobody went." if not r["marked_x"] else "A defender got there by the cross."
    follow = f"The cross found {run}; {TOUCH.get(r['next_touch'], r['next_touch'])}" if r["targeted"] else "The cross went elsewhere"
    if r["runner_shot"]:
        follow += f", shot (xG {r['runner_xg']:.2f}), {'goal' if r['runner_goal'] else 'no goal'}"
    ax.legend(handles=_legend_handles(), loc="upper left" if text != "none" else "upper center", ncol=4, frameon=False,
              fontsize=8.5 if text != "none" else 10, bbox_to_anchor=(0.0, 0.0) if text != "none" else (0.5, 0.0),
              handletextpad=0.5, columnspacing=1.2)
    if text == "none":
        fig.text(0.03, 0.97, title, fontsize=17, fontweight="bold", color=INK, va="top")
        fig.text(0.03, 0.915, f"{sub}. {run} {r['speed']:.1f} m/s, {gs}. {do} {went} {follow}.", fontsize=11.5, color=INK_2, va="top",
                 wrap=True)
    else:
        tx = fig.add_axes([0.58, 0.14, 0.41, 0.84]); tx.axis("off")
        blocks = [(title, 13, "bold", INK), (sub, 10, "normal", INK_2),
                  (f"{run} is running at {r['speed']:.1f} m/s; {gs}.", 10.5, "normal", INK),
                  (do, 10.5, "bold", INK),
                  (f"What happened: {went[0].lower() + went[1:]} {follow}.", 10.5, "normal", INK),
                  ("Example chosen to illustrate.", 9, "normal", INK_2)]
        y = 0.97
        for t, size, weight, color in blocks:
            w = textwrap.fill(t, width=int(52 * 10 / size))
            tx.text(0, y, w, va="top", fontsize=size, fontweight=weight, color=color, transform=tx.transAxes, linespacing=1.35)
            y -= (w.count("\n") + 1) * size * 1.35 * 1.2 / (0.84 * 6.2 * 72) + 0.045
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=dpi, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def three_steps_v2(runs: pl.DataFrame, free: pl.DataFrame, path: Path) -> pl.DataFrame:
    """Figure 1, version 2 (same numbers as `figures.three_steps`, which it returns in the same form)."""
    speed_order = ["< 2", "2-4", "4-6", "6+"]
    group_order = ["goal-side defender within 4 m", "unmarked, picked up by the cross", "unmarked, still free"]
    d = runs.with_columns(pl.col("speed").cut([2, 4, 6], labels=speed_order, left_closed=True).alias("speed_band"))
    a_disc = _rates(d.filter(pl.col("split") == "discovery"), "speed_band", "y", speed_order)
    a_held = _rates(d.filter(pl.col("split") == "confirmation"), "speed_band", "y", speed_order)
    f = free.filter(pl.col("targeted")).with_columns(
        pl.when(pl.col("status") == "marked").then(pl.lit(group_order[0]))
        .when(pl.col("marked_x")).then(pl.lit(group_order[1])).otherwise(pl.lit(group_order[2])).alias("group"))
    b = _rates(f, "group", "won_ball", group_order)

    def style(ax):
        for s in ["top", "right", "left"]:
            ax.spines[s].set_visible(False)
        ax.spines["bottom"].set_color(INK_2)
        ax.tick_params(colors=INK_2, length=0, labelsize=9.5)
        ax.yaxis.grid(True, color=GRID, lw=0.8)
        ax.set_axisbelow(True)
        ax.set_ylim(0, 0.8)
        ax.set_yticks([0, 0.2, 0.4, 0.6, 0.8], ["0%", "20%", "40%", "60%", "80%"])

    def bars(ax, x, t, colors, width, label_size=9.5):
        rr, lo, hi = t["rate"].to_numpy(), t["lo"].to_numpy(), t["hi"].to_numpy()
        ax.bar(x, rr, width=width, color=colors, zorder=2)
        ax.errorbar(x, rr, yerr=[rr - lo, hi - rr], fmt="none", ecolor=INK, elinewidth=0.9, capsize=3, capthick=0.9, zorder=3, alpha=0.6)
        for xi, ri, h in zip(x, rr, hi):
            ax.text(xi, h + 0.015, f"{ri:.0%}", ha="center", va="bottom", fontsize=label_size, color=INK, zorder=4)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.8), gridspec_kw={"width_ratios": [4, 3.3], "wspace": 0.2})
    x = np.arange(len(speed_order))
    w = 0.32
    bars(ax1, x - w / 2 - 0.015, a_disc, LIGHT, w)
    bars(ax1, x + w / 2 + 0.015, a_held, DARK, w, label_size=10)
    style(ax1)
    ax1.set_xticks(x, [f"{s} m/s\n(n = {n1} / {n2})" for s, n1, n2 in zip(speed_order, a_disc["n"], a_held["n"])])
    ax1.set_xlabel("Runner's speed at the moment of the cross", color=INK_2, fontsize=9.5)
    ax1.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=LIGHT), plt.Rectangle((0, 0), 1, 1, color=DARK)],
               labels=["first 10 matches (discovery)", "10 matches held out until the test"], frameon=False, fontsize=9, loc="upper left")
    ax1.text(0, 1.17, "1. The cross finds the runners arriving at speed", transform=ax1.transAxes, fontsize=11.5, color=INK,
             fontweight="bold", va="bottom")
    ax1.text(0, 1.03, "Share of cross runners the cross picks out.\nPassed a pre-registered test on the held-out matches.",
             transform=ax1.transAxes, fontsize=9.5, color=INK_2, va="bottom", linespacing=1.3)

    xb = np.arange(len(group_order))
    bars(ax2, xb, b, [LIGHT, LIGHT, ATT], 0.46, label_size=10)
    style(ax2)
    labels = ["Marked\n(goal-side\nwithin 4 m)", "Unmarked,\npicked up\nby the cross", "Unmarked,\nstill free\nat the cross"]
    ax2.set_xticks(xb, [f"{s}\n(n = {n})" for s, n in zip(labels, b["n"])])
    ax2.set_xlabel("The runner a second before the cross", color=INK_2, fontsize=9.5)
    ax2.text(0, 1.17, "2. Left unmarked, he wins the ball far more often", transform=ax2.transAxes, fontsize=11.5, color=INK,
             fontweight="bold", va="bottom")
    ax2.text(0, 1.03, "Share of picked-out runners who win the ball (first touch).\nAll 20 matches; exploratory.",
             transform=ax2.transAxes, fontsize=9.5, color=INK_2, va="bottom", linespacing=1.3)
    fig.text(0.01, -0.11, f"Lines: 95% intervals. Left: {runs.height} runners SkillCorner tags as cross runners. Right: {f.height} picked out "
             f"of {free.height} runners seen in tracking a second before the cross. 482 open-play crosses, 20 A-League 2024/25 matches.",
             fontsize=8.5, color=INK_2)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return pl.concat([
        a_disc.rename({"speed_band": "band"}).with_columns(pl.lit("picked out | discovery").alias("panel")),
        a_held.rename({"speed_band": "band"}).with_columns(pl.lit("picked out | held-out").alias("panel")),
        b.rename({"group": "band"}).with_columns(pl.lit("won the ball | picked out, a second before, all 20").alias("panel")),
    ], how="vertical_relaxed").select("panel", "band", pl.col("k", "n").cast(pl.Int64), "rate", "lo", "hi")
