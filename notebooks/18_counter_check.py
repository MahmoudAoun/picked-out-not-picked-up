"""Are the unmarked runners just counter-attacks? (post-hoc check, 16 Dec 2026, Mahmoud's question). EXPLORATORY.

The cards look like counter-attacks, with defenders running back behind the attackers. Splits fixed before looking at
outcomes: SkillCorner's defending phase at the cross (settled = low / medium / high block; broken = transition, quick
break, direct, chaotic; a model output) and, from tracking, the outfield defenders running towards their own goal at
>= 2 m/s a second before the cross (median split). Step 16's results are then repeated within each split.
Needs 03 and 16. Run from the repo root:
    PYTHONPATH=. python notebooks/18_counter_check.py
"""
import numpy as np
import polars as pl

from src.data.loading import PROCESSED_DIR, RAW_DIR, load_match_meta, load_players, load_tracking
from src.features.free_runners import AHEAD_S, BEFORE_S, RUN_SPEED, ZONE_M, defenders_at, moment
from src.models.logistic import match_bootstrap

IN = PROCESSED_DIR / "crosses"
OUT_TXT = PROCESSED_DIR / "counter_check_output.txt"
KEY = ["match_id", "possession_id"]
SETTLED = ["low_block", "medium_block", "high_block"]
B, SEED = 2000, 0

lines: list[str] = []


def log(*parts: object) -> None:
    line = " ".join(str(p) for p in parts)
    print(line)
    lines.append(line)


pl.Config.set_tbl_hide_dataframe_shape(True)
pl.Config.set_tbl_hide_column_data_types(True)
pl.Config.set_tbl_rows(20)
sits = pl.read_parquet(IN / "S_situations.parquet").filter((pl.col("phase") != "set_play") & (pl.col("end_type") == "pass"))
phases = pl.concat([pl.read_csv(f, infer_schema_length=0) for f in sorted(RAW_DIR.glob("matches/*/*_phases_of_play.csv"))], how="diagonal").select(
    pl.col("match_id").cast(pl.Int64), pl.col("frame_start").cast(pl.Int64), pl.col("frame_end").cast(pl.Int64),
    pl.col("team_out_of_possession_phase_type").alias("def_phase"))
label = (sits.select(KEY + ["t_d"]).join(phases, on="match_id").filter(pl.col("t_d").is_between(pl.col("frame_start"), pl.col("frame_end")))
         .group_by(KEY).agg(pl.col("def_phase").first()))
back = []
for mid in sits["match_id"].unique().sort().to_list():
    meta, players, trk = load_match_meta(mid), load_players(mid), load_tracking(mid)
    cm = sits.filter(pl.col("match_id") == mid).select("possession_id", "t_d", "team_id", "period", "carrier_id")
    d = (defenders_at(moment(cm, BEFORE_S), trk, players, meta)
         .join(players.select(pl.col("player_id").alias("def_id"), "role"), on="def_id", how="left")
         .filter((pl.col("role") != "GK") & pl.col("mx").is_not_null())
         .with_columns(((pl.col("mx") - pl.col("x")) / AHEAD_S * pl.col("goal_x").sign()).alias("v_back")))  # speed towards own goal line
    back.append(d.group_by("possession_id").agg((pl.col("v_back") >= RUN_SPEED).sum().alias("n_back"), pl.len().alias("n_def"))
                .with_columns(pl.lit(mid).alias("match_id")))
C = (sits.select(KEY).join(label, on=KEY, how="left").join(pl.concat(back), on=KEY, how="left")
     .with_columns(pl.when(pl.col("def_phase").is_in(SETTLED)).then(pl.lit("settled"))
                   .when(pl.col("def_phase").is_null()).then(pl.lit("no label")).otherwise(pl.lit("broken")).alias("sk")))
med = C["n_back"].median()
C = C.with_columns(pl.when(pl.col("n_back") > med).then(pl.lit("running back")).otherwise(pl.lit("not running back")).alias("trk"))

log("# Are the unmarked runners just counter-attacks? Post-hoc check (16 Dec), EXPLORATORY: all 20 matches")
log(f"\n== The crosses ({C.height}): SkillCorner's defending phase at the cross ==")
log(C.group_by("def_phase").len().sort("len", descending=True))
log(f"\n== Outfield defenders running towards their own goal at >= {RUN_SPEED:.0f} m/s {BEFORE_S:.0f} s before the cross: median {med:.0f} ==")
log(C.group_by("n_back").len().sort("n_back"))
log(C.group_by("sk", "trk").len().sort("sk", "trk"))

F = (pl.read_parquet(IN / "free_runners.parquet").filter((pl.col("before_s") == BEFORE_S) & (pl.col("zone") == ZONE_M))
     .join(C, on=KEY, how="left").with_columns((pl.col("status") != "marked").alias("unmarked")))
log("\n== Runners a second before: share unmarked, by split (no outcomes) ==")
for col in ["sk", "trk"]:
    log(F.group_by(col).agg(pl.len().alias("runners"), pl.col("unmarked").mean().round(2).alias("unmarked"),
                            (pl.col("status") == "wrong side").mean().round(2).alias("wrong side")).sort(col))
log(f"unmarked runners in settled crosses: {F.filter(pl.col('unmarked') & (pl.col('sk') == 'settled')).height} of {F.filter(pl.col('unmarked')).height}")


def diff(d: pl.DataFrame, a: pl.Expr, b: pl.Expr, col: str = "won_ball") -> str:
    """Mean of `col` where a minus where b, with a match-bootstrap 95% CI."""
    v, g = d[col].cast(pl.Float64).to_numpy(), d["match_id"].to_numpy()
    ia, ib = d.select(a).to_series().to_numpy(), d.select(b).to_series().to_numpy()

    def stat(i: np.ndarray) -> float:
        x, z = v[i][ia[i]], v[i][ib[i]]
        return x.mean() - z.mean() if len(x) and len(z) else np.nan

    bt = match_bootstrap(v, g, stat, n=B, seed=SEED)
    return (f"{v[ia].mean():.2f} (n = {ia.sum()}) vs {v[ib].mean():.2f} (n = {ib.sum()}): {v[ia].mean() - v[ib].mean():+.2f} "
            f"[{np.nanquantile(bt, .025):+.2f}, {np.nanquantile(bt, .975):+.2f}]")


P = F.filter(pl.col("targeted"))
log("\n== Picked-out runners, won the ball: unmarked vs marked a second before; unmarked: still free vs picked up by the cross ==")
for col, val in [("sk", "settled"), ("sk", "broken"), ("trk", "not running back"), ("trk", "running back")]:
    d = P.filter(pl.col(col) == val)
    u = d.filter(pl.col("unmarked"))
    log(f"{val:17s} unmarked vs marked      {diff(d, pl.col('unmarked'), ~pl.col('unmarked'))}")
    log(f"{'':17s} still free vs picked up {diff(u, ~pl.col('marked_x'), pl.col('marked_x'))}")
both = P.filter((pl.col("sk") == "settled") & (pl.col("trk") == "not running back"))
log(f"settled and not running back: unmarked vs marked {diff(both, pl.col('unmarked'), ~pl.col('unmarked'))}")
log("\ngoals by picked-out unmarked runners, by split:")
log(P.filter(pl.col("unmarked") & pl.col("runner_goal")).group_by("sk", "trk").len().sort("sk", "trk"))

C.write_parquet(IN / "counter_check.parquet")
OUT_TXT.write_text("\n".join(lines) + "\n", encoding="utf-8")
log(f"\nwritten: {OUT_TXT}, {IN / 'counter_check.parquet'}")
