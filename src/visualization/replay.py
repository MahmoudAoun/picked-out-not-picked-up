"""Tracking replay of one unmarked runner (for the video; illustration, not evidence).

Plays the seconds around a cross from SkillCorner tracking, freezes a second before the ball is played to show what a
defender could see then (the runner's goal-side zone, the best-placed defender's path, where everyone was heading),
plays the last second at half speed (the race), pauses at the cross and follows the ball. Same geometry as the
runner card (`cross_card.runner_card`): attacking frame, goal at the top. Written as an MP4 (H.264, plays in
QuickTime, browsers and slide software) when `ffmpeg` is installed, else as an animated GIF (Pillow only).
"""
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # fixed pixel size whatever the screen
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np
import polars as pl
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch, Patch, Polygon
from mplsoccer import VerticalPitch
from PIL import Image

from src.data.loading import FPS, attack_sign, load_ball, load_events, load_match_meta, load_players, load_tracking
from src.features.free_runners import AHEAD_S, SPEED_WINDOW
from src.visualization.cross_card import ATT, DEF, INK, INK_2, TOUCH, ZONE, lens_polygon

OUT_FPS = 25
LINE = "#c8c8c8"


@dataclass
class Shot:
    """One output frame: tracking frame (fractional), how long it is shown, and what is drawn on it."""
    f: float
    ms: int
    caption: tuple[str, str]
    zone: float = 0.0  # alpha of the goal-side zone and the defender's path (0 = hidden)
    heading: bool = False  # arrows: where each player was heading (at the freeze only)
    tag: str = ""  # e.g. "half speed"
    extra: dict = field(default_factory=dict)


def _positions(trk: pl.DataFrame, frames: np.ndarray) -> dict[int, dict[int, tuple[float, float, bool]]]:
    out: dict[int, dict[int, tuple[float, float, bool]]] = {}
    for q in trk.filter(pl.col("frame").is_in(frames)).iter_rows(named=True):
        out.setdefault(q["frame"], {})[q["player_id"]] = (q["x"], q["y"], bool(q["is_detected"]))
    return out


def _at(pos: dict, f: float) -> dict[int, tuple[float, float, bool]]:
    """Positions at a fractional frame: linear between the two tracking frames around it (or the nearest one)."""
    known = sorted(pos)
    f0 = max([k for k in known if k <= f], default=known[0])
    f1 = min([k for k in known if k >= f], default=known[-1])
    a, b = pos[f0], pos[f1]
    w = 0.0 if f1 == f0 else (f - f0) / (f1 - f0)
    out = {}
    for pid in set(a) | set(b):
        if pid in a and pid in b:
            out[pid] = (a[pid][0] + w * (b[pid][0] - a[pid][0]), a[pid][1] + w * (b[pid][1] - a[pid][1]), a[pid][2] and b[pid][2])
        else:
            out[pid] = a.get(pid) or b[pid]
    return out


def _ball_at(ball: dict[int, tuple[float, float, float]], f: float) -> tuple[float, float, float] | None:
    """Ball (x, y, z) at a fractional frame; None if no ball was tracked within a frame of it."""
    a, b = ball.get(int(np.floor(f))), ball.get(int(np.ceil(f)))
    if a is None or b is None:
        return a or b
    w = f - np.floor(f)
    return tuple(a[i] + w * (b[i] - a[i]) for i in range(3))


def captions(r: dict, names: dict[int, str]) -> dict[str, tuple[str, str]]:
    """The text for each beat, generated from the review row (step 16), so every number comes from the pipeline."""
    run, dn = r["runner"], r["best_placed_defender"]
    cover = "no defender goal-side of him" if r["gs_d"] is None else f"nearest defender goal-side {r['gs_d']:.1f} m away"
    if r["status"] == "wrong side":
        cover += f"; {names.get(r['near_id'], '?')} is {r['near_d']:.1f} m from him but on the wrong side"
    if r["reachable"] and r["shift"] == 0:
        move = f"{dn} is already heading for the space in front of him (black arrow)."
    elif r["reachable"]:
        move = f"{dn} could get there, goal-side of him, with a {r['shift']:.1f} m change of course (black arrow)."
    else:
        move = (f"Nobody can reach him now: the closest, {dn}, would need {r['shift']:.1f} m (dashed). "
                f"He had to be picked up when the ball went wide.")
    if r["marked_x"]:
        cross = (f"The cross: a defender has won the race, goal-side of {run} ({r['gs_d_x']:.1f} m).", "")
    else:
        gs = "nobody goal-side of him" if r["gs_d_x"] is None else f"nearest defender goal-side {r['gs_d_x']:.1f} m"
        cross = (f"The cross: {run} is still free ({gs}).", "")
    if r["targeted"]:
        after = f"The cross finds {run}; {TOUCH.get(r['next_touch'], r['next_touch'])}."
    else:
        after = "The cross goes elsewhere."
    if r["runner_shot"]:
        after += f" He shoots (xG {r['runner_xg']:.2f}): {'goal' if r['runner_goal'] else 'no goal'}."
    return {
        "intro": (f"{r['crossing_team']} attack, {r['defending_team']} defend ({r['time_end']}).",
                  "The ball goes wide; the defence runs back towards goal."),
        "freeze": (f"A second before the cross: {run} runs in at {r['speed']:.1f} m/s, unmarked.", cover[0].upper() + cover[1:] + "."),
        "move": (f"A second before the cross: {run} runs in at {r['speed']:.1f} m/s, unmarked.", move),
        "race": ("The race to the space in front of him.", move),
        "cross": cross,
        "after": (after, ""),
    }


def replay(r: dict, path: Path, before_s: float = 4.0, after_s: float = 3.0, size: tuple[float, float] = (12.8, 7.2),
           dpi: int = 150, footnote: str = "Example chosen to illustrate.") -> Path:
    """Write a GIF replay of the review row `r` (one runner unmarked a second before the cross; step 16's review table)."""
    mid, t0, tc = r["match_id"], r["t_d"], r["t_cross"]
    meta, players = load_match_meta(mid), load_players(mid)
    names = {p["id"]: p["short_name"] for p in meta["players"]}
    team = dict(players.select("player_id", "team_id").iter_rows())
    role = dict(players.select("player_id", "role").iter_rows())
    sign = attack_sign(meta, r["team_id"], r["period"])
    runner, defender = r["player_id"], r["def_id"]

    # where the clip ends: shortly after the runner's shot, else after_s past the cross
    ev = load_events(mid).filter((pl.col("event_type") == "player_possession") & pl.col("frame_start").is_between(tc + 1, tc + 6 * FPS))
    mine = ev.filter(pl.col("player_id") == runner).sort("frame_start")
    f_end = tc + int(after_s * FPS)
    if r["runner_shot"] and mine.height:
        f_end = int(mine["frame_end"][0]) + int(1.2 * FPS)
    f_start = tc - int(before_s * FPS)
    frames = np.arange(f_start - SPEED_WINDOW - 15, f_end + 1)
    trk = load_tracking(mid).filter(pl.col("period") == r["period"])
    pos = _positions(trk, frames)
    ball = {q["frame"]: (q["x"], q["y"], q["z"] or 0.0) for q in
            load_ball(mid).filter(pl.col("frame").is_between(f_start, f_end)).iter_rows(named=True)}
    cap = captions(r, names)

    # the timeline: (from, to, speed) plays and holds, in output frames
    shots: list[Shot] = []

    def play(a: float, b: float, speed: float, caption, **kw):
        step = FPS / OUT_FPS * speed
        for f in np.arange(a, b, step):
            shots.append(Shot(float(f), int(1000 / OUT_FPS), caption, **kw))

    def hold(f: float, ms: int, caption, fade: int = 0, **kw):
        for i in range(fade):
            shots.append(Shot(f, int(1000 / OUT_FPS), caption, **{**kw, "zone": kw.get("zone", 0) * (i + 1) / (fade + 1)}))
        shots.append(Shot(f, ms, caption, **kw))

    play(f_start, t0, 1.0, cap["intro"])
    hold(t0, 2200, cap["freeze"], heading=True, tag="paused")
    hold(t0, 3800, cap["move"], fade=8, zone=1.0, heading=True, tag="paused")
    play(t0, tc, 0.5, cap["race"], zone=0.6, tag="half speed")
    hold(tc, 2200, cap["cross"], zone=0.6, tag="paused")
    play(tc, f_end, 1.0, cap["after"], zone=0.3)
    hold(f_end, 2500, cap["after"], zone=0.3)

    def xy(x, y):
        return np.asarray(y) * sign, np.asarray(x) * sign

    fig = plt.figure(figsize=size, dpi=dpi, facecolor="white")
    ax = fig.add_axes([0.02, 0.09, 0.96, 0.74])
    pitch = VerticalPitch(pitch_type="skillcorner", pitch_length=meta["pitch_length"], pitch_width=meta["pitch_width"], half=True,
                          pad_bottom=-12, line_color=LINE, line_zorder=1, linewidth=1.5)
    pitch.draw(ax=ax)
    flip = -1 if ax.xaxis_inverted() else 1
    handles = [Line2D([], [], marker="o", ls="", ms=11, mfc=ATT, mec="white", label="attacker"),
               Line2D([], [], marker="o", ls="", ms=11, mfc=DEF, mec="white", label="defender"),
               Line2D([], [], marker="o", ls="", ms=8, mfc="white", mec=INK, label="ball"),
               Patch(fc=ZONE, ec=INK_2, ls="--", label="goal-side zone (within 4 m of where he is heading)"),
               Line2D([], [], color=INK, lw=2, label="best-placed defender's path"),
               Line2D([], [], marker="o", ls="", ms=11, mfc=ATT, mec="white", alpha=0.35, label="faded: off camera, estimated")]
    fig.legend(handles=handles, loc="lower center", ncol=6, frameon=False, fontsize=10.5, bbox_to_anchor=(0.5, 0.005),
               handletextpad=0.4, columnspacing=1.6)
    fig.text(0.985, 0.075, f"{footnote} SkillCorner tracking, A-League 2024/25.", ha="right", va="bottom", fontsize=9, color=INK_2)

    # fixed overlays, defined a second before the cross
    now0 = _at(pos, t0)
    prev0 = _at(pos, t0 - SPEED_WINDOW)
    head = np.array([r["x"] + r["vx"] * AHEAD_S, r["y"] + r["vy"] * AHEAD_S])
    lens = lens_polygon(head, np.array([r["goal_x"], 0.0]))
    d0 = now0.get(defender)

    dyn: list = []
    images: list[Image.Image] = []
    durations: list[int] = []
    for s in shots:
        for a in dyn:
            a.remove()
        dyn = []
        now = _at(pos, s.f)
        if s.zone > 0:
            dyn.append(ax.add_patch(Polygon(np.c_[xy(lens[:, 0], lens[:, 1])], closed=True, fc=ZONE, ec=INK_2, lw=1.0, ls="--",
                                            alpha=s.zone, zorder=2)))
            if d0 is not None:
                dyn.append(ax.add_patch(FancyArrowPatch(xy(d0[0], d0[1]), xy(r["spot_x"], r["spot_y"]), arrowstyle="-|>,head_length=8,head_width=5",
                                                        color=INK, lw=2.2, alpha=s.zone, zorder=7, shrinkA=8, shrinkB=0,
                                                        ls="-" if r["reachable"] else (0, (4, 3)))))
        if s.heading:
            for pid, (x, y, det) in now0.items():
                if pid in prev0 and role.get(pid) != "GK" and pid in team:
                    hx = x + (x - prev0[pid][0]) * (AHEAD_S * FPS / SPEED_WINDOW)
                    hy = y + (y - prev0[pid][1]) * (AHEAD_S * FPS / SPEED_WINDOW)
                    col = ATT if team[pid] == r["team_id"] else DEF
                    key = pid in (runner, defender)
                    dyn.append(ax.add_patch(FancyArrowPatch(xy(x, y), xy(hx, hy), arrowstyle="-|>,head_length=6,head_width=3.5", color=col,
                                                            lw=1.8 if key else 1.2, alpha=1 if key else 0.55, zorder=4, shrinkA=6, shrinkB=0)))
        for pid in (runner, defender):  # 1-second trails: the race
            pts = [_at(pos, f).get(pid) for f in np.arange(max(s.f - FPS, f_start), s.f + 0.01, 1.0)]
            pts = [p for p in pts if p is not None]
            if len(pts) > 1 and pid is not None:
                px, py = xy([p[0] for p in pts], [p[1] for p in pts])
                dyn += ax.plot(px, py, color=ATT if pid == runner else DEF, lw=3, alpha=0.35, solid_capstyle="round", zorder=4)
        for pid, (x, y, det) in now.items():
            if pid not in team:
                continue
            key = pid in (runner, defender)
            col = ATT if team[pid] == r["team_id"] else DEF
            dyn.append(ax.scatter(*xy(x, y), s=210 if key else 120, color=col, edgecolors=INK if key else "white",
                                  linewidths=2.2 if key else 1.2, alpha=1.0 if det else 0.35, zorder=6 if key else 5,
                                  marker="s" if role.get(pid) == "GK" else "o"))
            if key:
                hx, _ = xy(x, y)
                other = now.get(defender if pid == runner else runner)
                side = 1 if other is None or (hx * flip) >= (xy(*other[:2])[0] * flip) else -1
                dyn.append(ax.annotate(names.get(pid, "?"), xy(x, y), xytext=(12 * side, -5), textcoords="offset points",
                                       ha="left" if side > 0 else "right", va="top", fontsize=12, color=INK, zorder=9,
                                       bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.85)))
        b = _ball_at(ball, s.f)
        if b is not None:  # drawn bigger when it is in the air
            dyn.append(ax.scatter(*xy(b[0], b[1]), s=55 + 18 * min(b[2], 6), color="white", edgecolors=INK, linewidths=1.4, zorder=8))
        line1, line2 = s.caption
        dyn.append(fig.text(0.02, 0.965, line1, ha="left", va="top", fontsize=17, fontweight="bold", color=INK))
        if line2:
            dyn.append(fig.text(0.02, 0.905, line2, ha="left", va="top", fontsize=14, color=INK))
        t = (s.f - tc) / FPS
        clock = "the cross" if abs(t) < 0.05 else f"{abs(t):.1f} s {'before' if t < 0 else 'after'} the cross"
        dyn.append(fig.text(0.985, 0.845, clock, ha="right", va="top", fontsize=13, color=INK_2))
        if s.tag:
            dyn.append(fig.text(0.985, 0.805, s.tag, ha="right", va="top", fontsize=13, fontweight="bold", color=INK,
                                bbox=dict(boxstyle="round,pad=0.3", fc="#f0f0f0", ec="none")))
        fig.canvas.draw()
        images.append(Image.fromarray(np.asarray(fig.canvas.buffer_rgba())[..., :3]))
        durations.append(s.ms)
    plt.close(fig)

    path.parent.mkdir(parents=True, exist_ok=True)
    if shutil.which("ffmpeg") and path.suffix == ".mp4":
        return _save_mp4(images, durations, path)
    path = path.with_suffix(".gif")
    # one shared palette (taken from the busiest frame) so colours do not flicker between frames
    ref = images[max(range(len(shots)), key=lambda i: shots[i].zone + shots[i].heading)].quantize(colors=255, method=Image.Quantize.MEDIANCUT)
    frames_p = [im.quantize(palette=ref, dither=Image.Dither.NONE) for im in images]
    frames_p[0].save(path, save_all=True, append_images=frames_p[1:], duration=durations, loop=0, optimize=False, disposal=1)
    return path


def _save_mp4(images: list[Image.Image], durations: list[int], path: Path) -> Path:
    """Constant 25 fps H.264: each frame repeated for its duration (pauses become repeated frames)."""
    w, h = images[0].size
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(OUT_FPS), "-i", "-",
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-movflags", "+faststart", str(path)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for im, ms in zip(images, durations):
        raw = im.tobytes()
        for _ in range(max(1, round(ms * OUT_FPS / 1000))):
            proc.stdin.write(raw)
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg failed")
    return path
