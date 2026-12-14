"""Cross card (PC12): one cross at the moment of delivery, with threat scores, the R circle and what followed."""
import textwrap
from pathlib import Path

import matplotlib.pyplot as plt
import polars as pl
from mplsoccer import VerticalPitch

from src.data.loading import FPS, PROCESSED_DIR, load_ball, load_events, load_match_meta, load_players, load_tracking
from src.features.crosses import attack_sign_expr
from src.features.priority import RADIUS_M

ATT, DEF, INK, INK_2 = "#257de0", "#f47230", "#191919", "#666666"
TRAIL_S, BALL_MAX_S = 1.0, 2.5
FIG_H = 5.6


def _shots_after(match_id: int, team_id: int, period: int, t_d: int) -> pl.DataFrame:
    xg = pl.read_parquet(PROCESSED_DIR / "crosses" / "shots_xg.parquet").filter(pl.col("match_id") == match_id)
    ev = load_events(match_id)
    return (
        ev.filter((pl.col("event_type") == "player_possession") & (pl.col("end_type") == "shot") & (pl.col("team_id") == team_id)
                  & (pl.col("period") == period) & pl.col("frame_end").is_between(t_d, t_d + 10 * FPS))
        .select("event_id", "player_id", "frame_end", pl.col("game_interruption_after").is_in(["goal_for", "goal_against"]).fill_null(False).alias("goal"))
        .join(xg.select("event_id", "xg_heldout"), on="event_id", how="left")
        .sort("frame_end")
    )


def cross_card(cross: dict, cands: pl.DataFrame, path: Path, note: str = "", move: dict | None = None) -> None:
    """Draw one cross at t_d in the attacking frame (goal at the top).

    `cross` is a row of priority_crosses.parquet; `cands` the candidates of that cross from
    priority_candidates.parquet (player_id, threat). `move` (optional, from assignment_crosses.parquet) draws the
    best single change: def_x, def_y (actual position at t_d), spot_x, spot_y (suggested spot), plus names and U values. Players' last second of movement is drawn as a trail;
    the ball's path after the cross (until the next possession, at most 2.5 s) is dotted.
    """
    mid, t_d = cross["match_id"], cross["t_d"]
    meta, players = load_match_meta(mid), load_players(mid)
    names = {p["id"]: p["short_name"] for p in meta["players"]}
    half = meta["pitch_length"] / 2
    sign_df = pl.DataFrame({"team_id": [cross["team_id"]], "period": [cross["period"]]}).select(attack_sign_expr(meta))
    sign = sign_df.item()
    trk = (load_tracking(mid).filter(pl.col("frame").is_between(t_d - int(TRAIL_S * FPS), t_d))
           .join(players.select("player_id", "team_id", "role"), on="player_id")
           .with_columns((pl.col("x") * sign).alias("ax"), (pl.col("y") * sign).alias("ay")))
    now = trk.filter(pl.col("frame") == t_d)
    nxt = load_events(mid).filter((pl.col("event_type") == "player_possession") & (pl.col("frame_start") > t_d))["frame_start"].min()
    t_end = min(nxt or t_d + int(BALL_MAX_S * FPS), t_d + int(BALL_MAX_S * FPS))
    ball = load_ball(mid).filter(pl.col("frame").is_between(t_d, t_end)).with_columns((pl.col("x") * sign).alias("ax"), (pl.col("y") * sign).alias("ay"))
    shots = _shots_after(mid, cross["team_id"], cross["period"], t_d)
    threat = dict(zip(cands["player_id"].to_list(), cands["threat"].to_list()))
    top = cross["top_id"]

    fig = plt.figure(figsize=(12, FIG_H))
    ax = fig.add_axes([0.0, 0.0, 0.55, 1.0])
    pitch = VerticalPitch(pitch_type="skillcorner", pitch_length=meta["pitch_length"], pitch_width=meta["pitch_width"], half=True,
                          pad_bottom=-14, line_color="#c8c8c8", line_zorder=1)
    pitch.draw(ax=ax)
    for pid, tr in trk.sort("frame").group_by("player_id"):
        is_att = tr["team_id"][0] == cross["team_id"]
        pitch.plot(tr["ax"], tr["ay"], ax=ax, color=ATT if is_att else DEF, lw=1.5, alpha=0.45, zorder=2)
    if ball.height:
        pitch.plot(ball["ax"], ball["ay"], ax=ax, color=INK_2, lw=1.2, ls=":", zorder=2)
    for r in now.iter_rows(named=True):
        is_att = r["team_id"] == cross["team_id"]
        size = 170 if r["player_id"] == top else 90
        pitch.scatter(r["ax"], r["ay"], ax=ax, s=size, color=ATT if is_att else DEF, edgecolors=INK if r["player_id"] == top else "white",
                      linewidth=2 if r["player_id"] == top else 1, marker="s" if r["role"] == "GK" else "o", zorder=4)
        if r["player_id"] in threat:
            is_top = r["player_id"] == top
            lab = f"{threat[r['player_id']]:.0%}"
            ax.annotate(lab, (r["ay"], r["ax"]), xytext=(9, 5), textcoords="offset points", ha="left", va="bottom",
                        fontsize=10 if is_top else 8.5, color=INK, zorder=7, fontweight="bold" if is_top else "normal",
                        bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))
    tt = now.filter(pl.col("player_id") == top)
    ax.add_patch(plt.Circle((tt["ay"][0], tt["ax"][0]), RADIUS_M, fill=False, ls="--", lw=1.2, color=INK, zorder=5))
    if move is not None:
        ax.annotate("", xy=(move["spot_y"] * sign, move["spot_x"] * sign), xytext=(move["def_y"] * sign, move["def_x"] * sign),
                    arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.6, shrinkA=5, shrinkB=0), zorder=8)
        ax.scatter(move["spot_y"] * sign, move["spot_x"] * sign, s=90, facecolors="none", edgecolors=DEF, linewidths=1.8, zorder=8)
    cr = now.filter(pl.col("player_id") == cross["carrier_id"])
    pitch.scatter(cr["ax"], cr["ay"], ax=ax, s=40, color="white", edgecolors=INK, linewidth=1, zorder=6)  # ball at the crosser's feet

    # Text panel
    tx = fig.add_axes([0.57, 0.02, 0.42, 0.96]); tx.axis("off")
    clock = cross.get("clock", "")
    gs = cross["gs_d"]
    cover = "no defender closer to goal than him at all" if gs is None else f"nearest defender closer to goal than him: {gs:.1f} m"
    near = f"{names.get(cross['near_id'], '?')}, {cross['near_d']:.1f} m away" if cross["near_id"] is not None else "none"
    if cross["near_id"] is not None and cross["near_d"] <= RADIUS_M:
        near += ", but not closer to goal than him"
    if shots.height:
        s0 = shots.row(0, named=True)
        follow = (f"{shots.height} shot{'s' if shots.height > 1 else ''} within 10 s, xG {shots['xg_heldout'].fill_null(0).sum():.2f}. "
                  f"First by {names.get(s0['player_id'], '?')} ({'the top threat' if s0['player_id'] == top else 'not the top threat'}), "
                  f"{'goal' if shots['goal'].any() else 'no goal'}.")
    else:
        follow = "No shot within 10 s."
    blocks = [
        ("Rule broken: the likeliest target was left alone" if cross["broken_4"] else "Rule kept: the likeliest target was covered", 12.5, "bold", INK),
        (f"{cross.get('crossing_team', '')} cross vs {cross.get('defending_team', '')}, {clock}", 9.5, "normal", INK_2),
        (f"Top threat (bold, circled): {names[top]}, {cross['threat']:.0%} chance of being picked out, running at {cross['speed']:.1f} m/s.", 10, "normal", INK),
        (f"Covered within {RADIUS_M:.0f} m? No: {cover}. Nearest defender: {near}." if cross["broken_4"]
         else f"Covered within {RADIUS_M:.0f} m: {cover}.", 10, "normal", INK),
        (f"Why: {cross['diagnosis']}.", 10, "normal", INK),
        (f"What followed: {follow}", 10, "normal", INK),
    ]
    if move is not None:
        gap = ((move["def_x"] - move["spot_x"]) ** 2 + (move["def_y"] - move["spot_y"]) ** 2) ** 0.5
        say = {"keep going": f"keep going: his run a second earlier led goal-side of {move['att_name']}, but he slowed or turned",
               "get goal-side": f"get goal-side of {move['att_name']}: he was close but level with or behind him",
               "tighten": f"tighten on {move['att_name']}: he was goal-side but more than {RADIUS_M:.0f} m away",
               "pick him up": f"pick up {move['att_name']}: get goal-side and within {RADIUS_M:.0f} m"}
        blocks += [
            (f"Instruction for {move['def_name']} (arrow): {say[move['instruction']]}"
             + (" (switching from the man he was covering)." if move.get("switch") else ".")
             + f" Attacker label: {move['label']}.", 10, "bold", INK),
            (f"{move['def_name']} ends {gap:.1f} m from where he was, covering {move['att_name']}. From his "
             f"path a second earlier that is " + (f"an easy move: a smaller course change than {1 - move['shift_pct']:.0%} of the ones defenders make."
             if move["shift_pct"] < 0.5 else f"a bigger course change than {move['shift_pct']:.0%} of the ones defenders make."), 10, "normal", INK),
            (f"Danger left uncovered: {move['U_actual'] / move['D']:.0%} as played, {move['U_single'] / move['D']:.0%} with this one change, "
             f"{move['U_coord'] / move['D']:.0%} with the best coordinated change.", 10, "normal", INK),
        ]
    blocks += [
        ("Percentages: held-out chance that the cross is aimed at that attacker. Dashed circle: 4 m around the top threat. "
         "Lines: last second of movement; dotted: the ball after the cross.", 8.5, "normal", INK_2),
    ]
    if note:
        blocks.append((note, 8.5, "normal", INK_2))
    y = 0.98
    for text, size, weight, color in blocks:
        wrapped = textwrap.fill(text, width=int(60 * 10 / size))
        tx.text(0, y, wrapped, va="top", fontsize=size, fontweight=weight, color=color, transform=tx.transAxes, linespacing=1.3)
        y -= (wrapped.count("\n") + 1) * size * 1.3 * 1.15 / (0.96 * FIG_H * 72) + 0.035
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
