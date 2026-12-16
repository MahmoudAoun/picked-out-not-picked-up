"""Body pose: did the defender look at the runner and still not go? (PO1-PO7, written 2026-12-16). EXPLORATORY case study.

SkillCorner's open body pose covers 2 of our 20 matches (1925299, 1996435). For each runner from step 16 in those
matches: where the defender's head pointed in the 2 s up to a second before the cross (T), whether he looked at the
runner (head within 30 degrees), whether he was watching the ball, and what he then did (step 16: within reach,
picked up by the cross). Counts only: too few for a test. No shots, xG or goals are read.
Needs 16 and the pose archives (downloaded once, about 1.2 GB, into data/raw/bodypose/). Run from the repo root:
    PYTHONPATH=. python notebooks/19_pose_look.py [--sanity] [--card]
"""
import sys
from pathlib import Path

import numpy as np
import polars as pl

from src.data.loading import PROCESSED_DIR, load_match_meta, load_players, load_tracking
from src.data.pose_loading import POSE_MATCHES, download_pose, pose_frames
from src.features.free_runners import BEFORE_S, ZONE_M
from src.features.pose import angle_between, head_direction
from src.features.priority import RADIUS_M, candidate_defender_pairs

IN = PROCESSED_DIR / "crosses"
OUT_TXT = PROCESSED_DIR / "pose_look_output.txt"
WINDOW_S = 2.0  # PO2
LOOK_DEG, LOOK_SENS, VIEW_DEG = 30.0, (20.0, 45.0), 90.0  # PO4
MIN_FRAMES = 10  # PO5
KEY = ["match_id", "possession_id"]

lines: list[str] = []


def log(*parts: object) -> None:
    line = " ".join(str(p) for p in parts)
    print(line)
    lines.append(line)


pl.Config.set_tbl_hide_dataframe_shape(True)
pl.Config.set_tbl_hide_column_data_types(True)
pl.Config.set_tbl_width_chars(200)
pl.Config.set_tbl_cols(20)

# --- PO1: runners and their defender -----------------------------------------------------------------------
rev = pl.read_parquet(IN / "free_runners_review.parquet").filter(pl.col("match_id").is_in(POSE_MATCHES))
runs = pl.read_parquet(IN / "free_runners.parquet").filter(
    (pl.col("before_s") == BEFORE_S) & (pl.col("zone") == ZONE_M) & pl.col("match_id").is_in(POSE_MATCHES))
pairs = [rev.select(KEY + ["player_id", "def_id", "t_d", "t_cross", "reachable", "marked_x", "speed", "status"])
         .with_columns(pl.lit("unmarked").alias("group"))]
for mid in POSE_MATCHES:
    m = runs.filter((pl.col("match_id") == mid) & (pl.col("status") == "marked"))
    pr = (candidate_defender_pairs(m, load_tracking(mid), load_players(mid), load_match_meta(mid))
          .filter(pl.col("goal_side") & (pl.col("dist") <= RADIUS_M)).sort("dist").group_by("possession_id", "player_id", maintain_order=True).first())
    pairs.append(m.join(pr.select("possession_id", "player_id", "def_id"), on=["possession_id", "player_id"], how="left")
                 .select(KEY + ["player_id", "def_id", "t_d", "t_cross", pl.lit(True).alias("reachable"), "marked_x", "speed", "status"])
                 .with_columns(pl.lit("marked").alias("group")))
PAIRS = pl.concat(pairs, how="vertical_relaxed").filter(pl.col("def_id").is_not_null())

# --- PO2-PO4: head direction in the window, frame by frame ---------------------------------------------------
rows = []
for mid in POSE_MATCHES:
    archive = download_pose(mid)
    pm = PAIRS.filter(pl.col("match_id") == mid)
    window = {r["t_d"]: range(int(np.ceil(2.5 * (r["t_d"] - WINDOW_S * 10))), int(np.floor(2.5 * r["t_d"])) + 1) for r in pm.iter_rows(named=True)}
    frames = pose_frames(archive, {f for w in window.values() for f in w})
    for r in pm.iter_rows(named=True):
        for f in window[r["t_d"]]:
            rec = frames.get(f)
            if rec is None:
                continue
            ps = {p["player_id"]: p for p in rec["player_data"]}
            d, a = ps.get(r["def_id"]), ps.get(r["player_id"])
            h = head_direction(d["joints"]) if d else None
            row = dict(match_id=mid, possession_id=r["possession_id"], player_id=r["player_id"], def_id=r["def_id"], pose_frame=f,
                       t_to_T=(f - 2.5 * r["t_d"]) / 25.0, has_joints=bool(d and d["joints"]), gated=h is not None,
                       dx=d["x"] if d else None, dy=d["y"] if d else None, hx=None, hy=None, to_runner=None, to_ball=None)
            if h is not None and a is not None:
                row |= dict(hx=float(h[0]), hy=float(h[1]),
                            to_runner=angle_between(h, np.array([a["x"] - d["x"], a["y"] - d["y"]])))
                b = rec["ball_data"]
                if b and b.get("x") is not None:
                    row["to_ball"] = angle_between(h, np.array([b["x"] - d["x"], b["y"] - d["y"]]))
            rows.append(row)
FR = pl.DataFrame(rows, infer_schema_length=None)
FR.write_parquet(IN / "pose_look_frames.parquet")

per = (FR.group_by(KEY + ["player_id", "def_id"]).agg(
    pl.len().alias("frames"), pl.col("has_joints").sum().alias("with_joints"), pl.col("gated").sum().alias("gated"),
    *[(pl.col("to_runner") <= deg).sum().alias(f"look{int(deg)}") for deg in (LOOK_DEG, *LOOK_SENS)],
    pl.col("to_runner").sort_by("t_to_T").drop_nulls().last().alias("to_runner_T"),
    (pl.col("to_ball") <= LOOK_DEG).sum().alias("ball30"),
    pl.col("t_to_T").filter(pl.col("to_runner") <= LOOK_DEG).max().alias("last_look_s"),
    ((pl.col("to_runner") <= LOOK_DEG) & (pl.col("to_ball") > LOOK_DEG)).sum().alias("runner_not_ball"))
    .with_columns((pl.col("gated") >= MIN_FRAMES).alias("usable"),
                  *[(pl.col(f"look{d}") > 0).alias(f"looked{d}") for d in (30, 20, 45)],
                  (pl.col("to_runner_T") <= VIEW_DEG).alias("in_view_T"),
                  (pl.col("ball30") / pl.col("gated")).alias("ball_share")))
P = PAIRS.join(per, on=KEY + ["player_id", "def_id"], how="left").with_columns(pl.col("usable").fill_null(False))
P.write_parquet(IN / "pose_look.parquet")

log("# Body pose: did the defender look at the runner? (PO1-PO7), EXPLORATORY case study: matches 1925299 and 1996435")
log(f"\n== PO1, PO5: pairs and pose coverage (window {WINDOW_S:.0f} s up to T, head gate 15 cm, usable = >= {MIN_FRAMES} gated frames of about 51) ==")
log(P.group_by("group").agg(pl.len().alias("pairs"), pl.col("frames").is_not_null().sum().alias("defender in pose file"),
                            (pl.col("with_joints").fill_null(0) > 0).sum().alias("any joints"),
                            pl.col("usable").sum().alias("usable"), pl.col("gated").median().alias("median gated frames")).sort("group"))

if "--sanity" in sys.argv:  # one cross at T, every defender's head direction; no outcomes
    import matplotlib.pyplot as plt
    from mplsoccer import VerticalPitch

    from src.features.crosses import attack_sign_expr
    u = P.filter(pl.col("usable") & (pl.col("group") == "unmarked")).sort(KEY).row(0, named=True)
    mid, pid, T = u["match_id"], u["possession_id"], u["t_d"]
    meta, players = load_match_meta(mid), load_players(mid)
    rec = pose_frames(download_pose(mid), {int(round(2.5 * T))})[int(round(2.5 * T))]
    team = runs.filter((pl.col("match_id") == mid) & (pl.col("possession_id") == pid))["team_id"][0]
    period = runs.filter((pl.col("match_id") == mid) & (pl.col("possession_id") == pid))["period"][0]
    sign = pl.DataFrame({"team_id": [team], "period": [period]}).select(attack_sign_expr(meta)).item()
    side = dict(players.select("player_id", "team_id").iter_rows())
    fig, ax = plt.subplots(figsize=(8, 6))
    VerticalPitch(pitch_type="skillcorner", pitch_length=meta["pitch_length"], pitch_width=meta["pitch_width"], half=True,
                  pad_bottom=-14, line_color="#c8c8c8").draw(ax=ax)
    for p in rec["player_data"]:
        col = "#257de0" if side.get(p["player_id"]) == team else "#f47230"
        ax.scatter(p["y"] * sign, p["x"] * sign, s=60, color=col, zorder=4, edgecolors="white")
        h = head_direction(p["joints"]) if p["joints"] else None
        if h is not None:
            ax.annotate("", xy=((p["y"] + 4 * h[1]) * sign, (p["x"] + 4 * h[0]) * sign), xytext=(p["y"] * sign, p["x"] * sign),
                        arrowprops=dict(arrowstyle="-|>", color=col, lw=1.2), zorder=5)
    b = rec["ball_data"]
    ax.scatter(b["y"] * sign, b["x"] * sign, s=30, color="white", edgecolors="k", zorder=6)
    ax.set_title(f"Sanity: head directions at T (4 m arrows), match {mid}, possession {pid}", fontsize=9)
    fig.savefig("figures/gallery/pose_sanity.png", dpi=150, bbox_inches="tight", facecolor="white")
    print("written: figures/gallery/pose_sanity.png")
    sys.exit(0)

# --- PO7: counts ----------------------------------------------------------------------------------------------
U = P.filter(pl.col("usable"))
un, mk = U.filter(pl.col("group") == "unmarked"), U.filter(pl.col("group") == "marked")
log("\n== PO7: unmarked runners (usable pairs): was he in the middle of the best-placed defender's view (head within 30 deg) in the 2 s up to T? ==")
log(un.group_by(pl.col("looked30").alias("in central view"), pl.col("reachable").alias("within reach"), pl.col("marked_x").alias("picked up by the cross"))
    .len().sort("in central view", "within reach", "picked up by the cross", descending=True))
key = un.filter(pl.col("looked30") & pl.col("reachable") & ~pl.col("marked_x"))
log(f"KEY: in central view, within reach, not picked up by the cross: {key.height} of {un.height} usable unmarked runners "
    f"({un.filter(pl.col('reachable')).height} within reach; {un.filter(pl.col('reachable') & pl.col('looked30')).height} of those in central view)")
log(f"in central view: unmarked {un['looked30'].mean():.0%} (n = {un.height}) vs markers at their man {mk['looked30'].mean():.0%} (n = {mk.height})")
log(f"sensitivity, in central view within 20 / 30 / 45 deg: unmarked {un['looked20'].mean():.0%} / {un['looked30'].mean():.0%} / {un['looked45'].mean():.0%}; "
    f"markers {mk['looked20'].mean():.0%} / {mk['looked30'].mean():.0%} / {mk['looked45'].mean():.0%}")
log(f"runner in view at T (within 90 deg of the head at the last gated frame): unmarked {un['in_view_T'].mean():.0%}, markers {mk['in_view_T'].mean():.0%}")
log(f"ball-watching (share of gated frames with the head within 30 deg of the ball), median: unmarked runners' defender "
    f"{un['ball_share'].median():.0%}, markers {mk['ball_share'].median():.0%}")
log(f"key cell: frames with him in central view median {key['look30'].median():.0f} of about 51; last such frame median {-key['last_look_s'].median():.1f} s before T")
log(f"post-hoc split (16 Dec, after seeing the key cell; descriptive): in central view while the ball was not (head within 30 deg of him and "
    f"more than 30 deg from the ball, >= 3 frames, i.e. he turned to him): key cell {(key['runner_not_ball'] >= 3).sum()} of {key.height}; "
    f"all unmarked {(un['runner_not_ball'] >= 3).sum()} of {un.height}; markers {(mk['runner_not_ball'] >= 3).sum()} of {mk.height}")
log(f"never in central view in the 2 s: unmarked {(~un['looked30']).sum()} of {un.height}; behind his head at T (more than 90 deg): "
    f"{(~un['in_view_T'].fill_null(False)).sum()} of {un.height}")
log("\nkey-cell cases:")
log(key.sort("look30", "speed", descending=True).select(KEY + ["player_id", "def_id", "speed", "look30", "runner_not_ball", "last_look_s", "ball_share", "status"]))

if "--card" in sys.argv:  # rule fixed before drawing (PO card rule)
    from src.visualization.cross_card import runner_card
    if key.height == 0:
        log("card: no case meets the rule")
    else:
        c = key.sort(["look30", "speed"], descending=True).row(0, named=True)
        f = (pl.col("match_id") == c["match_id"]) & (pl.col("possession_id") == c["possession_id"])
        r = rev.filter(f & (pl.col("player_id") == c["player_id"])).row(0, named=True)
        fr = FR.filter(f & (pl.col("player_id") == c["player_id"]) & pl.col("gated"))
        look = fr.filter(pl.col("to_runner") <= LOOK_DEG).sort("to_runner").row(0, named=True)
        at_t = fr.sort("t_to_T").row(-1, named=True)
        cones = [dict(x=look["dx"], y=look["dy"], ux=look["hx"], uy=look["hy"], ls="--", label=f"{-look['t_to_T']:.1f} s earlier"),
                 dict(x=at_t["dx"], y=at_t["dy"], ux=at_t["hx"], uy=at_t["hy"], ls="-", label="now")]
        when = "right up to this picture" if c["last_look_s"] > -0.1 else f"the last time {-c['last_look_s']:.1f} s before"
        extra = (f"Body pose: in the 2 s before this picture, {r['runner']} was in the middle of {r['best_placed_defender']}'s view (head "
                 f"within 30 degrees of him) in {c['look30']} of {c['gated']} frames, {when}. He could have reached him and did not pick "
                 f"him up. Cones: where his head pointed (dashed: {-look['t_to_T']:.1f} s earlier; shaded: now).")
        runner_card(r, Path("figures/gallery/pose_looked.png"), extra=extra, cones=cones)
        log(f"card: figures/gallery/pose_looked.png ({r['runner']}, {r['best_placed_defender']}, {r['time_end']})")

OUT_TXT.write_text("\n".join(lines) + "\n", encoding="utf-8")
log(f"\nwritten: {OUT_TXT}, {IN / 'pose_look.parquet'}, {IN / 'pose_look_frames.parquet'}")
