"""Exploration: how wrong are SkillCorner's estimated positions? Jump at re-detection vs gap length.

For each run of estimated (not detected) frames of a player, compare the last estimated position with
the first detected one after it. If SkillCorner bridged the gap with knowledge of where the player
reappears, the jump is ~ one frame of running (< 1 m); if it extrapolated forward only, the jump
grows with the gap. Run from the repo root:
    PYTHONPATH=. python notebooks/02_extrapolation_check.py
"""
import polars as pl

from src.data.loading import FPS, load_tracking, match_ids

runs = []
for mid in match_ids():
    t = load_tracking(mid).sort("player_id", "frame")
    t = t.with_columns(
        run=(pl.col("is_detected") != pl.col("is_detected").shift(1)).fill_null(True).cum_sum().over("player_id", "period"),
        step=((pl.col("x") - pl.col("x").shift(1)) ** 2 + (pl.col("y") - pl.col("y").shift(1)) ** 2)
        .sqrt()
        .over("player_id", "period"),
        contiguous=(pl.col("frame") - pl.col("frame").shift(1) == 1).over("player_id", "period"),
    )
    # Step into the first detected frame of each detected run = jump at re-detection.
    entry = t.filter(pl.col("is_detected") & (pl.col("run") != pl.col("run").shift(1).over("player_id", "period")))
    gaps = (
        t.filter(~pl.col("is_detected"))
        .group_by("player_id", "period", "run")
        .agg(gap_s=pl.len() / FPS, gap_contig=pl.col("contiguous").all())
        .with_columns(next_run=pl.col("run") + 1)
    )
    j = entry.join(gaps, left_on=["player_id", "period", "run"], right_on=["player_id", "period", "next_run"])
    runs.append(j.filter("contiguous" & pl.col("gap_contig")).select("gap_s", jump_m="step").with_columns(match_id=pl.lit(mid)))
    # Typical frame-to-frame step while detected, for reference.
    runs.append(
        t.filter(pl.col("is_detected") & pl.col("is_detected").shift(1).over("player_id", "period") & pl.col("contiguous"))
        .select(pl.lit(0.0).alias("gap_s"), jump_m="step")
        .sample(n=20000, seed=0)
        .with_columns(match_id=pl.lit(mid))
    )

df = pl.concat(runs)
bins = [0.05, 1, 3, 5, 10, 20, 60]
out = (
    df.with_columns(gap_bin=pl.col("gap_s").cut(bins, labels=["detected", "0.1-1s", "1-3s", "3-5s", "5-10s", "10-20s", "20-60s", ">60s"]))
    .group_by("gap_bin")
    .agg(
        n=pl.len(),
        median_m=pl.col("jump_m").median().round(2),
        p75_m=pl.col("jump_m").quantile(0.75).round(2),
        p90_m=pl.col("jump_m").quantile(0.9).round(2),
        share_over_4m=(pl.col("jump_m") > 4).mean().round(3),
    )
    .sort("gap_bin")
)
pl.Config.set_tbl_rows(20)
print(out)
