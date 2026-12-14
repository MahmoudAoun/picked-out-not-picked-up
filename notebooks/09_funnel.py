"""Exploratory (all 20 matches, after the confirmation run): from the runner to the goal.

What `targeted` and `received` mean in practice (what happens next), the funnel runner -> picked out
-> receives -> shoots -> xG -> goal, where goals after crosses come from in xG, and whether the
runner's separation at the cross relates to each step. Nothing here is a pre-registered test.
Needs 03 (shots_xg) and 07 (confirmation_runs). Run from the repo root:
    PYTHONPATH=. python notebooks/09_funnel.py
"""
import numpy as np
import polars as pl

from src.data.loading import FPS, PROCESSED_DIR, load_events, load_players

IN = PROCESSED_DIR / "crosses"
NEXT_S, RUNNER_SHOT_S, CROSS_SHOT_S = 5, 3, 10
# Goal-label fixes found in notebooks/06_goal_counts.py: own goal on the attacker's shot, label on the assist.
EXTRA_GOALS = {(2016236, "8_179"), (1925299, "8_790")}

runs = pl.read_parquet(IN / "confirmation_runs.parquet").join(
    pl.read_parquet(IN / "S_runs.parquet").select("match_id", "run_id", "runner_id", "team_id", "period", "t_d"),
    on=["match_id", "run_id"],
)
xg = pl.read_parquet(IN / "shots_xg.parquet").select("match_id", pl.col("event_id").alias("shot_id"), "xg_heldout", "header")

poss, roles = [], []
for mid in runs["match_id"].unique().sort().to_list():
    ev = load_events(mid).filter(pl.col("event_type") == "player_possession")
    poss.append(ev.select(
        pl.lit(mid).alias("match_id"), "event_id", "player_id", pl.col("team_id").alias("p_team"), pl.col("period").alias("p_period"),
        "frame_start", "frame_end", "end_type", "game_interruption_after",
    ))
    roles.append(load_players(mid).select(pl.lit(mid).alias("match_id"), "player_id", (pl.col("role") == "GK").alias("is_gk")))
poss = pl.concat(poss).join(pl.concat(roles), on=["match_id", "player_id"], how="left")
shots = (
    poss.filter(pl.col("end_type") == "shot")
    .with_columns(
        (pl.col("game_interruption_after").is_in(["goal_for", "goal_against"]).fill_null(False)
         | pl.struct("match_id", "event_id").map_elements(lambda r: (r["match_id"], r["event_id"]) in EXTRA_GOALS, return_dtype=pl.Boolean)
         ).alias("goal"))
    .join(xg, left_on=["match_id", "event_id"], right_on=["match_id", "shot_id"], how="left")
)

# --- What happens next: first possession after the cross ---------------------------------------
nxt = (
    runs.select("match_id", "run_id", "runner_id", "team_id", "period", "t_d")
    .join(poss, on="match_id")
    .filter((pl.col("p_period") == pl.col("period")) & (pl.col("frame_start") > pl.col("t_d"))
            & (pl.col("frame_start") <= pl.col("t_d") + NEXT_S * FPS))
    .sort("frame_start")
    .group_by("match_id", "run_id").first()
    .select("match_id", "run_id", pl.when(pl.col("player_id") == pl.col("runner_id")).then(pl.lit("the runner"))
            .when(pl.col("p_team") == pl.col("team_id")).then(pl.lit("another attacker"))
            .when(pl.col("is_gk")).then(pl.lit("goalkeeper"))
            .otherwise(pl.lit("a defender")).alias("next_touch"))
)
# Runner's own shot: a possession of the runner that starts within 3 s of the cross and ends in a shot.
rshot = (
    runs.select("match_id", "run_id", "runner_id", "t_d")
    .join(shots, left_on=["match_id", "runner_id"], right_on=["match_id", "player_id"])
    .filter((pl.col("frame_start") > pl.col("t_d")) & (pl.col("frame_start") <= pl.col("t_d") + RUNNER_SHOT_S * FPS))
    .sort("frame_start").group_by("match_id", "run_id").first()
    .select("match_id", "run_id", pl.lit(True).alias("runner_shot"), pl.col("xg_heldout").alias("runner_xg"),
            pl.col("goal").alias("runner_goal"), pl.col("header").alias("runner_header"))
)
df = (
    runs.join(nxt, on=["match_id", "run_id"], how="left").join(rshot, on=["match_id", "run_id"], how="left")
    .with_columns(pl.col("next_touch").fill_null("nobody within 5 s"), pl.col("runner_shot").fill_null(False),
                  pl.col("runner_goal").fill_null(False))
)

pl.Config.set_tbl_hide_dataframe_shape(True)
pl.Config.set_tbl_hide_column_data_types(True)
pl.Config.set_tbl_width_chars(250)
pl.Config.set_tbl_cols(20)
pl.Config.set_tbl_rows(30)

print("== 1. What `targeted` and `received` mean: who touches the ball next (within 5 s) ==")
for lab, d in [("picked out and received", df.filter(pl.col("targeted") & pl.col("received"))),
               ("picked out, not received", df.filter(pl.col("targeted") & ~pl.col("received"))),
               ("not picked out", df.filter(~pl.col("targeted")))]:
    t = d.group_by("next_touch").len().sort("len", descending=True).with_columns((pl.col("len") / d.height).round(2).alias("share"))
    print(f"-- {lab} (n={d.height})"); print(t)
print("received without targeted:", df.filter(pl.col("received") & ~pl.col("targeted")).height)

print(f"\n== 2. Funnel, runner level ({df.height} runners in {df.select('match_id', 'possession_id').n_unique()} delivered open-play crosses) ==")
pk, rc = df.filter(pl.col("targeted")), df.filter(pl.col("received"))
rs = df.filter(pl.col("runner_shot"))
print(f"runners {df.height} -> picked out {pk.height} -> received {rc.height} -> runner shot within 3 s {rs.height} "
      f"-> runner goals {int(rs['runner_goal'].sum())}; runner xG total {rs['runner_xg'].sum():.1f}")
print(f"runner shots: from received {rs.filter(pl.col('received')).height}, from picked out but not received "
      f"{rs.filter(pl.col('targeted') & ~pl.col('received')).height}, from not picked out {rs.filter(~pl.col('targeted')).height}; "
      f"headers {int(rs['runner_header'].sum())}")
print(f"shot rate: per received {rs.filter(pl.col('received')).height / rc.height:.0%}; goals per runner shot "
      f"{rs['runner_goal'].mean():.0%}; mean xG per runner shot {rs['runner_xg'].mean():.3f}")

print("\n== 3. Cross level: any shot by the crossing team within 10 s (482 delivered open-play crosses) ==")
crosses = df.group_by("match_id", "possession_id").agg(pl.col("team_id").first(), pl.col("period").first(), pl.col("t_d").first())
cs = (
    crosses.join(shots, on="match_id")
    .filter((pl.col("p_team") == pl.col("team_id")) & (pl.col("p_period") == pl.col("period"))
            & (pl.col("frame_end") >= pl.col("t_d")) & (pl.col("frame_end") <= pl.col("t_d") + CROSS_SHOT_S * FPS))
    .select("match_id", "event_id", "xg_heldout", "goal", "header").unique()
)
print(f"crosses in this runner sample {crosses.height}; distinct shots {cs.height}, xG {cs['xg_heldout'].sum():.1f}, goals {int(cs['goal'].sum())}")

print("\n== 4. Do goals after crosses come from high-xG chances? (distinct shots within 10 s of these crosses) ==")
band = [0.05, 0.15, 0.3]
labels = ["< 0.05", "0.05-0.15", "0.15-0.30", "0.30+"]
for lab, d in [("shots after crosses", cs), ("all other shots with xG", shots.join(cs.select("match_id", "event_id"), on=["match_id", "event_id"], how="anti").drop_nulls("xg_heldout"))]:
    t = d.with_columns(pl.col("xg_heldout").cut(band, labels=labels).alias("xG band")).group_by("xG band").agg(
        pl.len().alias("shots"), pl.col("goal").sum().alias("goals"), pl.col("xg_heldout").sum().round(1).alias("xG")).sort("xG band")
    print(f"-- {lab}: {d.height} shots, {int(d['goal'].sum())} goals, {d['xg_heldout'].sum():.1f} xG"); print(t)

print("\n== 5. Does the runner's separation at the cross relate to each step? (all 20 matches, exploratory) ==")
t = df.with_columns(pl.col("sep").cut([2, 4], labels=["<=2 m tracked", "2-4 m", "4+ m free"]).alias("separation")).group_by("separation").agg(
    pl.len().alias("runners"),
    pl.col("targeted").mean().round(2).alias("picked out"),
    pl.col("received").filter(pl.col("targeted")).mean().round(2).alias("received | picked"),
    pl.col("runner_shot").sum().alias("runner shots"),
    pl.col("runner_xg").mean().round(3).alias("xG per shot"),
    pl.col("runner_xg").sum().round(1).alias("xG"),
    pl.col("runner_goal").sum().alias("goals"),
    (pl.col("runner_xg").sum() / pl.len()).round(3).alias("xG per runner"),
).sort("separation")
print(t)

print("\n== 6. Runner shots after crosses: do they score more or less than their xG? ==")
for lab, d in [("all runner shots", rs), ("headers", rs.filter(pl.col("runner_header") == 1)), ("feet", rs.filter(pl.col("runner_header") == 0))]:
    print(f"{lab}: {d.height} shots, xG {d['runner_xg'].sum():.1f}, goals {int(d['runner_goal'].sum())}")
all_xg = shots.drop_nulls("xg_heldout")
print(f"reference, all shots with xG: {all_xg.height} shots, xG {all_xg['xg_heldout'].sum():.1f}, goals {int(all_xg['goal'].sum())}")
df.write_parquet(IN / "funnel_runs.parquet")
