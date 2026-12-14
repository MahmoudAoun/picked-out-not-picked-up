"""Exploratory (all 20 matches, after the confirmation run). Two questions from Mahmoud, 10 Dec:

A. Runners vs players standing still: in the same area of the box, is a runner picked out more often
   than an attacker who is not running? Uses SkillCorner `passing_option` events (every teammate the
   crosser could pass to, with `targeted`) plus `cross_receiver` runs, for delivered open-play crosses.
B. After the ball is received: does a close defender at the moment of reception lower the chance of a
   shot and of a goal, given how good the reception spot is? Reception = the receiver's possession
   starting within 3 s of the cross. Spot value = geometry-only xG (distance, angle) at the reception point.
Nothing here is a pre-registered test. Run from the repo root:
    PYTHONPATH=. python notebooks/10_box_options_and_finishing.py
"""
import numpy as np
import polars as pl

from src.data.loading import FPS, PROCESSED_DIR, load_events, load_match_meta, load_players, load_tracking
from src.features.crosses import BOX_DEPTH, BOX_HALF_WIDTH, delivery_positions, duel_frames, duel_summary, run_features
from src.models.logistic import fit_logistic, match_bootstrap, predict_logistic
from src.models.xg import goal_angle

IN = PROCESSED_DIR / "crosses"
RECEPTION_S, NEAR_BOX_M = 3, 2.0
EXTRA_GOALS = {(2016236, "8_179"), (1925299, "8_790")}  # label fixes from notebooks/06_goal_counts.py

sits = pl.read_parquet(IN / "S_situations.parquet").filter((pl.col("phase") != "set_play") & (pl.col("end_type") == "pass"))
s_runs = pl.read_parquet(IN / "S_runs.parquet")
shots_xg = pl.read_parquet(IN / "shots_xg.parquet")
w_geo = fit_logistic(shots_xg.select("dist", "angle").to_numpy(), shots_xg["goal"].to_numpy().astype(float), 1.0)

opts, recs = [], []
for mid in sits["match_id"].unique().sort().to_list():
    meta, players, ev, trk = load_match_meta(mid), load_players(mid), load_events(mid), load_tracking(mid)
    half = meta["pitch_length"] / 2
    sm = sits.filter(pl.col("match_id") == mid)
    # A. everyone the crosser could pass to: passing options plus cross_receiver runners
    po = ev.filter((pl.col("event_type") == "passing_option") & pl.col("associated_player_possession_event_id").is_in(sm["possession_id"].implode())).select(
        pl.col("associated_player_possession_event_id").alias("possession_id"), "player_id", "targeted", "received")
    cr = s_runs.filter(pl.col("match_id") == mid).select("possession_id", pl.col("runner_id").alias("player_id"), "targeted", "received")
    o = (
        pl.concat([po, cr]).group_by("possession_id", "player_id").agg(pl.col("targeted").any(), pl.col("received").any())
        .join(cr.select("possession_id", "player_id").unique().with_columns(pl.lit(True).alias("runner_tag")), on=["possession_id", "player_id"], how="left")
        .join(sm.select("possession_id", "t_d", "team_id", "period", "carrier_id"), on="possession_id")
        .with_columns(pl.col("runner_tag").fill_null(False), pl.concat_str("possession_id", pl.lit(":"), "player_id").alias("run_id"),
                      pl.col("player_id").alias("runner_id"))
    )
    gs1 = pl.DataFrame(schema={"run_id": pl.String, "gs1_id": pl.Int64})
    o = (o.join(delivery_positions(o, trk, meta), on="run_id", how="left")
         .join(run_features(o, trk, gs1, meta).select("run_id", "speed", "closing_speed"), on="run_id", how="left"))
    o = o.with_columns(pl.lit(mid).alias("match_id"), (half - pl.col("runner_x")).alias("dist_goal_line"))
    opts.append(o)

    # B. receptions of these crosses within 3 s: the receiver's possession, its spot, pressure and outcome
    pp = ev.filter(pl.col("event_type") == "player_possession").select(
        pl.col("event_id").alias("rec_id"), "player_id", "team_id", "period", "frame_start", "x_start", "y_start", "end_type",
        "game_interruption_after", "separation_start")
    r = (
        sm.select("possession_id", "t_d", "team_id", "period")
        .join(pp, on=["team_id", "period"])
        .filter((pl.col("frame_start") > pl.col("t_d")) & (pl.col("frame_start") <= pl.col("t_d") + RECEPTION_S * FPS))
        .sort("frame_start").group_by("possession_id").first()
    )
    if r.height:
        df_runs = r.select(pl.col("rec_id").alias("run_id"), pl.col("player_id").alias("runner_id"), "team_id", "period",
                           pl.col("frame_start").alias("lo"), pl.col("frame_start").alias("hi"))
        press = duel_summary(duel_frames(df_runs, trk, players, meta)).select(pl.col("run_id").alias("rec_id"), "gs1_d", "closest_opp_d")
        r = r.join(press, on="rec_id", how="left").with_columns(pl.lit(mid).alias("match_id"), pl.lit(half).alias("half"))
        recs.append(r)

opts = pl.concat(opts, how="diagonal_relaxed")
recs = pl.concat(recs, how="diagonal_relaxed")

pl.Config.set_tbl_hide_dataframe_shape(True)
pl.Config.set_tbl_hide_column_data_types(True)
pl.Config.set_tbl_width_chars(250)
pl.Config.set_tbl_cols(20)

# --- A ------------------------------------------------------------------------------------------
box = opts.drop_nulls(["runner_x", "speed"]).filter(
    (pl.col("dist_goal_line") <= BOX_DEPTH + NEAR_BOX_M) & (pl.col("runner_y_rel").abs() <= BOX_HALF_WIDTH + NEAR_BOX_M))
n_cross = sits.height
covered = opts.group_by("match_id", "possession_id").agg(pl.col("targeted").any()).filter(pl.col("targeted")).height
print(f"== A. Who is picked out among everyone in or near the box ({n_cross} delivered open-play crosses) ==")
print(f"crosses whose target is among the listed options/runners: {covered} ({covered / n_cross:.0%})")
print(f"attackers in or within {NEAR_BOX_M:.0f} m of the box at the cross: {box.height} "
      f"({box['runner_tag'].sum()} tagged runners, {(~box['runner_tag']).sum()} not tagged)")
zones = box.with_columns(
    pl.col("dist_goal_line").cut([6, 11, 16.5], labels=["0-6 m (goal area)", "6-11 m (to the spot)", "11-16.5 m", "edge"]).alias("zone"),
    pl.col("speed").cut([2, 4], labels=["< 2 m/s (standing/walking)", "2-4 m/s", "4+ m/s (running)"]).alias("speed at the cross"),
)
for col in ["runner_tag", "speed at the cross"]:
    t = zones.group_by("zone", col).agg(pl.col("targeted").mean().round(2).alias("picked out"), pl.len().alias("n")).sort("zone", col)
    print(f"-- picked-out rate by distance from the goal line and {col}")
    print(t.pivot(on=col, index="zone", values=["picked out", "n"]))
X = zones.select("runner_x", "runner_y_rel", "crosser_x", "crosser_y_abs", "speed", "closing_speed").to_numpy()
w, _, sd = fit_logistic(X, zones["targeted"].to_numpy().astype(float), 1.0)
g = zones["match_id"].to_numpy()
yA = zones["targeted"].to_numpy().astype(float)
b = match_bootstrap(yA, g, lambda i: fit_logistic(X[i], yA[i], 1.0)[0][5], n=1000)
print(f"logistic picked out ~ location + speed + closing speed (all box players): speed {w[5]:+.2f} per SD "
      f"[{np.quantile(b, .025):+.2f}, {np.quantile(b, .975):+.2f}], closing speed {w[6]:+.2f}, runner_x (nearer goal) {w[1]:+.2f}")

# --- B ------------------------------------------------------------------------------------------
recs = recs.with_columns(
    ((pl.col("half") - pl.col("x_start")) ** 2 + pl.col("y_start") ** 2).sqrt().alias("dist"),
    pl.struct("x_start", "y_start", "half").map_elements(
        lambda s: float(goal_angle(np.array([s["x_start"]]), np.array([s["y_start"]]), s["half"])[0]), return_dtype=pl.Float64).alias("angle"),
    (pl.col("end_type") == "shot").alias("shot"),
)
recs = recs.with_columns(pl.Series("spot_xg", predict_logistic(w_geo, recs.select("dist", "angle").to_numpy())))
recs = (
    recs.join(shots_xg.select("match_id", pl.col("event_id").alias("rec_id"), "xg_heldout"), on=["match_id", "rec_id"], how="left")
    .with_columns(
        pl.col("xg_heldout").fill_null(0.0).alias("shot_xg"),
        (pl.col("shot") & (pl.col("game_interruption_after").is_in(["goal_for", "goal_against"]).fill_null(False)
         | pl.struct("match_id", "rec_id").map_elements(lambda s: (s["match_id"], s["rec_id"]) in EXTRA_GOALS, return_dtype=pl.Boolean))).alias("goal"),
        pl.col("gs1_d").fill_null(10.0).clip(upper_bound=10.0).alias("gs_sep"),
    )
)
print(f"\n== B. After the reception: {recs.height} crosses received by an attacker within {RECEPTION_S} s ==")
print(f"shots straight from the reception {int(recs['shot'].sum())}, xG {recs['shot_xg'].sum():.1f}, goals {int(recs['goal'].sum())}")
t = recs.with_columns(pl.col("gs_sep").cut([1, 2, 4], labels=["<=1 m", "1-2 m", "2-4 m", "4+ m"]).alias("goal-side defender at reception")).group_by(
    "goal-side defender at reception").agg(
    pl.len().alias("receptions"),
    pl.col("spot_xg").mean().round(3).alias("spot value (xG of the spot)"),
    pl.col("shot").mean().round(2).alias("shot rate"),
    pl.col("shot_xg").mean().round(3).alias("xG produced per reception"),
    (pl.col("shot_xg").sum() / pl.col("spot_xg").sum()).round(2).alias("xG produced / spot value"),
    pl.col("goal").sum().alias("goals"),
).sort("goal-side defender at reception")
print(t)
hi_spot = recs.filter(pl.col("spot_xg") >= 0.15)
print(f"-- receptions in high-value spots (spot xG >= 0.15): {hi_spot.height}")
print(hi_spot.with_columns((pl.col("gs_sep") <= 2).alias("defender within 2 m")).group_by("defender within 2 m").agg(
    pl.len().alias("n"), pl.col("spot_xg").mean().round(3).alias("spot value"), pl.col("shot").mean().round(2).alias("shot rate"),
    pl.col("shot_xg").mean().round(3).alias("xG produced"), pl.col("goal").sum().alias("goals")).sort("defender within 2 m"))
# Shot ~ spot value + separation at reception, with a match bootstrap for the separation coefficient.
Xb = np.c_[np.log(recs["spot_xg"].to_numpy() / (1 - recs["spot_xg"].to_numpy())), recs["gs_sep"].to_numpy()]
yb, gb = recs["shot"].to_numpy().astype(float), recs["match_id"].to_numpy()
wb, _, sdb = fit_logistic(Xb, yb, 1.0)
bb = match_bootstrap(yb, gb, lambda i: fit_logistic(Xb[i], yb[i], 1.0)[0][2], n=1000)
print(f"logistic shot ~ spot value + goal-side separation at reception: separation {wb[2]:+.2f} per SD "
      f"[{np.quantile(bb, .025):+.2f}, {np.quantile(bb, .975):+.2f}] (SD {sdb[1]:.1f} m)")
recs.write_parquet(IN / "receptions.parquet")
zones.write_parquet(IN / "box_options.parquet")

# --- A+B: overall danger per player in the box by speed at the cross (picked -> received -> xG/goal)
per = zones.join(recs.select("match_id", "possession_id", "player_id", "shot_xg", "goal"), on=["match_id", "possession_id", "player_id"], how="left").with_columns(
    pl.col("shot_xg").fill_null(0.0), pl.col("goal").fill_null(False),
    pl.when(pl.col("dist_goal_line") <= 11).then(pl.lit("0-11 m")).otherwise(pl.lit("11 m - edge")).alias("depth"))
print("\n== Danger per player in or near the box, by speed at the cross (all steps together) ==")
print(per.group_by("depth", "speed at the cross").agg(
    pl.len().alias("players"), pl.col("targeted").mean().round(2).alias("picked out"),
    pl.col("received").filter(pl.col("targeted")).mean().round(2).alias("received | picked"),
    (pl.col("shot_xg").sum() / pl.len()).round(3).alias("xG per player"), pl.col("goal").sum().alias("goals"),
).sort("depth", "speed at the cross"))
