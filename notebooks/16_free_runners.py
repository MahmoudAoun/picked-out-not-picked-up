"""Free runners a second before the cross (FR1-FR9, written 2026-12-15 in notes/crosses_definitions.md). EXPLORATORY.

For every delivered open-play cross, the picture a second before it (T = t_d - 1 s), which is what a defender could
see while he could still act: attackers running into the box (FR2); whether each had a goal-side defender within
4 m (FR3); whether the unmarked ones were picked up by the cross (FR4); which defender could most easily have taken
him from the path he was on, and the instruction (FR5-FR6). Then what followed (FR7-FR8) and sensitivity (FR9).
`--no-outcomes` stops before reading who was picked out, possessions, shots or goals.
Needs 03 (S_situations, S_runs, shots_xg) and 09 (funnel_runs, regression check). Run from the repo root:
    PYTHONPATH=. python notebooks/16_free_runners.py [--no-outcomes]
"""
import sys

import numpy as np
import polars as pl

from src.data.loading import FPS, PROCESSED_DIR, load_events, load_match_meta, load_players, load_tracking
from src.features.crosses import next_touch, player_shot, possessions, shot_possessions
from src.features.free_runners import (BEFORE_S, RUN_SPEED, ZONE_M, at_cross, attackers_at, best_placed, defenders_at, moment,
                                       momentum_deviation, positions_at, status)
from src.features.priority import RADIUS_M, candidate_coverage, candidate_defender_pairs, target_labels
from src.models.logistic import match_bootstrap

IN = PROCESSED_DIR / "crosses"
OUT_TXT = PROCESSED_DIR / "free_runners_output.txt"
OUT_TABLE = PROCESSED_DIR / "free_runners_review.csv"
NO_OUTCOMES = "--no-outcomes" in sys.argv
# (moment before the cross in s, runner zone in m): FR1/FR2 main first, then the FR9 sensitivity variants
VARIANTS = [(BEFORE_S, ZONE_M), (0.7, ZONE_M), (1.5, ZONE_M), (BEFORE_S, 5.0), (BEFORE_S, 6.0), (BEFORE_S, 10.0)]
NEXT_S, RUNNER_SHOT_S, CROSS_SHOT_S = 5, 3, 10
B, SEED = 2000, 0
KEY = ["match_id", "possession_id"]
RKEY = KEY + ["player_id"]

lines: list[str] = []


def log(*parts: object) -> None:
    line = " ".join(str(p) for p in parts)
    print(line)
    lines.append(line)


def coverage_now(rows: pl.DataFrame, trk: pl.DataFrame, players: pl.DataFrame, meta: dict, suffix: str = "") -> pl.DataFrame:
    """Nearest goal-side outfield defender (gs_d) and nearest outfield defender (near_d) of each row, at its t_d."""
    cov = candidate_coverage(candidate_defender_pairs(rows.filter(pl.col("x").is_not_null()), trk, players, meta))
    return cov.select("possession_id", "player_id", *[pl.col(c).alias(c + suffix) for c in ["gs_d", "near_d", "near_id", "near3_det"]])


def picture(rows: pl.DataFrame, trk: pl.DataFrame, players: pl.DataFrame, meta: dict) -> pl.DataFrame:
    """Coverage at T (rows' t_d) and at the cross (rows' t_cross) for attackers with a position at T."""
    rows = rows.filter(pl.col("x").is_not_null())
    out = rows.join(coverage_now(rows, trk, players, meta), on=["possession_id", "player_id"], how="left")
    return out.join(coverage_now(at_cross(rows, trk), trk, players, meta, "_x"), on=["possession_id", "player_id"], how="left")


def groups(radius: float = RADIUS_M) -> list[pl.Expr]:
    """FR3/FR4 labels for a radius: status at T, marked at the cross, and the five groups."""
    st = status(pl.col("gs_d"), pl.col("near_d"), radius)
    marked_x = pl.col("gs_d_x").fill_null(float("inf")) <= radius
    return [
        st.alias("status"),
        marked_x.alias("marked_x"),
        pl.when((st == "marked") & marked_x).then(pl.lit("1 marked, kept"))
        .when(st == "marked").then(pl.lit("2 marked, lost him"))
        .when(marked_x).then(pl.lit("3 unmarked, picked up by the cross"))
        .when(st == "wrong side").then(pl.lit("4 wrong side, still free"))
        .otherwise(pl.lit("5 free, still free")).alias("group"),
    ]


sits = pl.read_parquet(IN / "S_situations.parquet").filter((pl.col("phase") != "set_play") & (pl.col("end_type") == "pass"))
assert sits.height == 482, sits.height
s_runs = pl.read_parquet(IN / "S_runs.parquet")
tagged = pl.read_parquet(IN / "funnel_runs.parquet")

att, tag_rows, defs, marks, labels, names, clock, teams = [], [], {}, {}, [], [], [], []
for mid in sits["match_id"].unique().sort().to_list():
    meta, players, ev, trk = load_match_meta(mid), load_players(mid), load_events(mid), load_tracking(mid)
    cm = sits.filter(pl.col("match_id") == mid).select("possession_id", "t_d", "team_id", "period", "carrier_id")
    for before, zone in VARIANTS:
        ct = moment(cm, before)
        a = picture(attackers_at(ct, trk, players, meta, zone=zone), trk, players, meta)
        att.append(a.with_columns(pl.lit(mid).alias("match_id"), pl.lit(before).alias("before_s"), pl.lit(zone).alias("zone")))
        if (before, zone) == VARIANTS[0]:
            defs[mid] = defenders_at(ct, trk, players, meta)
            pairs = candidate_defender_pairs(a, trk, players, meta)
            marks[mid] = (pairs.filter(pl.col("goal_side") & (pl.col("dist") <= RADIUS_M)).select("possession_id", "def_id", "player_id")
                          .join(a.select("possession_id", "player_id", (pl.col("speed") < RUN_SPEED).fill_null(False).alias("standing")),
                                on=["possession_id", "player_id"]))
    # FR9 regression check: SkillCorner-tagged cross runners, whatever their zone or speed
    tr = (tagged.filter(pl.col("match_id") == mid).select("run_id", "possession_id", pl.col("runner_id").alias("player_id"), "t_d", "team_id", "period"))
    tr = positions_at(moment(tr, BEFORE_S), trk, "player_id", 0, "")
    tag_rows.append(picture(tr, trk, players, meta).with_columns(pl.lit(mid).alias("match_id")))
    labels.append(target_labels(ev, s_runs.filter(pl.col("match_id") == mid), cm["possession_id"]).with_columns(pl.lit(mid).alias("match_id")))
    names.append(pl.DataFrame([{"match_id": mid, "player_id": q["id"], "name": q["short_name"]} for q in meta["players"]]))
    clock.append(ev.filter(pl.col("event_type") == "player_possession").select(pl.lit(mid).alias("match_id"), pl.col("event_id").alias("possession_id"), "time_end"))
    home, away = meta["home_team"], meta["away_team"]
    teams.append(cm.select(pl.lit(mid).alias("match_id"), "possession_id",
                           pl.when(pl.col("team_id") == home["id"]).then(pl.lit(home["short_name"])).otherwise(pl.lit(away["short_name"])).alias("crossing_team"),
                           pl.when(pl.col("team_id") == home["id"]).then(pl.lit(away["short_name"])).otherwise(pl.lit(home["short_name"])).alias("defending_team")))

A = pl.concat(att, how="diagonal_relaxed").with_columns(groups())
T = pl.concat(tag_rows, how="diagonal_relaxed").with_columns(groups())
labels, names, clock, teams = pl.concat(labels), pl.concat(names), pl.concat(clock), pl.concat(teams)
run_tag = labels.filter(pl.col("run_tag")).select(RKEY + ["run_tag"])  # SkillCorner run labels, not outcomes

pl.Config.set_tbl_hide_dataframe_shape(True)
pl.Config.set_tbl_hide_column_data_types(True)
pl.Config.set_tbl_width_chars(250)
pl.Config.set_tbl_cols(20)
pl.Config.set_tbl_rows(40)
pl.Config.set_fmt_str_lengths(60)
log("# Free runners a second before the cross (FR1-FR9), EXPLORATORY: all 20 matches")

# --- Samples, runners and their status (no outcomes) -----------------------------------------------
IS_MAIN = (pl.col("before_s") == BEFORE_S) & (pl.col("zone") == ZONE_M)
main = A.filter(IS_MAIN)
R = main.filter(pl.col("is_runner"))
log(f"\n== FR1-FR3: the picture {BEFORE_S:.0f} s before the cross ==")
log(f"crosses {sits.height}; attackers in or within {ZONE_M:.0f} m of the box at T {main.height}; runners (>= {RUN_SPEED:.0f} m/s, not moving away "
    f"from goal) {R.height} in {R.select(KEY).unique().height} crosses; per cross median "
    f"{R.group_by(KEY).len()['len'].median():.0f}, max {R.group_by(KEY).len()['len'].max()}; runner speed at T median {R['speed'].median():.1f} m/s")
st = R.group_by("status").agg(pl.len().alias("runners"), (pl.len() / R.height).round(3).alias("share"),
                              pl.col("speed").median().round(1).alias("median speed"), pl.col("gs_d").median().round(1).alias("median goal-side m"))
log(st.sort("status"))
un = R.filter(pl.col("status") != "marked")
log(f"crosses with at least one unmarked runner {un.select(KEY).unique().height} of {sits.height}; "
    f"unmarked runners picked up by the cross {un['marked_x'].mean():.0%}")
log(R.group_by("group").agg(pl.len().alias("runners"), (pl.len() / R.height).round(3).alias("share")).sort("group"))

tg = R.join(run_tag, on=RKEY, how="left").with_columns(pl.col("run_tag").fill_null(False))
s_cross = s_runs.join(sits.select(KEY), on=KEY, how="semi").select(KEY + [pl.col("runner_id").alias("player_id")]).unique()
caught = s_cross.join(main.select(RKEY + ["is_runner", "speed", "closing_speed"]), on=RKEY, how="left")
log(f"SkillCorner tags: {tg['run_tag'].mean():.0%} of our runners are tagged cross runners; of {s_cross.height} tagged runners in these "
    f"crosses, {caught['is_runner'].fill_null(False).mean():.0%} are our runners at T (not in the zone at T "
    f"{caught['speed'].is_null().mean():.0%}; slower than {RUN_SPEED:.0f} m/s {(caught['speed'] < RUN_SPEED).fill_null(False).mean():.0%}; "
    f"moving away from goal {((caught['speed'] >= RUN_SPEED) & (caught['closing_speed'] < 0)).fill_null(False).mean():.0%})")
wo = R.filter(pl.col("is_detected") & pl.col("near3_det").fill_null(False))
log(f"well-observed runners (runner and his 3 nearest defenders detected at T): {wo.height} of {R.height}")

# --- FR5-FR6: who could have taken him (no outcomes) ------------------------------------------------
dev = np.sort(np.concatenate([momentum_deviation(d) for d in defs.values()]))
reach = float(np.quantile(dev, 0.95))
log(f"\n== FR5-FR6: the best-placed defender for each unmarked runner ==")
log(f"reach (AO3, recomputed): {len(dev)} defender-moments; deviation from the momentum point in the last second median "
    f"{np.median(dev):.2f} m, p95 {reach:.2f}, p99 {np.quantile(dev, .99):.2f}")
bp = []
for mid in sorted(defs):
    r = un.filter(pl.col("match_id") == mid)
    if r.height:
        bp.append(best_placed(r, defs[mid], marks[mid], reach).with_columns(pl.lit(mid).alias("match_id")))
bp = pl.concat(bp).with_columns(pl.col("shift").map_elements(lambda s: float(np.searchsorted(dev, s) / len(dev)), return_dtype=pl.Float64)
                                .alias("shift_pct"))
U = un.join(bp, on=RKEY, how="left")
assert U.height == un.height
log(U.group_by("instruction").agg(pl.len().alias("runners"), (pl.len() / U.height).round(2).alias("share"),
                                  pl.col("shift").median().round(2).alias("median course change m"),
                                  pl.col("leave_man").mean().round(2).alias("leave your man")).sort("runners", descending=True))
ok = U.filter(pl.col("reachable"))
log(f"reachable: {ok.height} of {U.height} ({ok.height / U.height:.0%}); course change median {ok['shift'].median():.2f} m "
    f"(smaller than {1 - ok['shift_pct'].median():.0%} of observed ones at the median); already on course (0 m) {(ok['shift'] == 0).mean():.0%}; "
    f"leave your man {ok['leave_man'].mean():.0%}")
# who picked him up, when he was picked up by the cross (positions only)
px = []
for mid in sorted(defs):
    u = U.filter((pl.col("match_id") == mid) & pl.col("marked_x") & pl.col("def_id").is_not_null())
    if u.height:
        d = defs[mid].select("possession_id", "def_id", "goal_x", "nx", "ny")
        p = (u.select("possession_id", "player_id", "def_id", "t_cross").join(d, on=["possession_id", "def_id"])
             .join(at_cross(u.select("possession_id", "player_id", "t_cross", "team_id", "period"), load_tracking(mid))
                   .select("possession_id", "player_id", pl.col("x").alias("ax"), pl.col("y").alias("ay")), on=["possession_id", "player_id"]))
        px.append(p.select(((pl.col("nx") - pl.col("ax")) ** 2 + (pl.col("ny") - pl.col("ay")) ** 2).sqrt().le(RADIUS_M)
                           & (((pl.col("nx") - pl.col("goal_x")) ** 2 + pl.col("ny") ** 2).sqrt()
                              < ((pl.col("ax") - pl.col("goal_x")) ** 2 + pl.col("ay") ** 2).sqrt())).to_series())
if px:
    px = pl.concat(px)
    log(f"unmarked runners picked up by the cross (with a named defender): {px.len()}; the named defender is one who picked him up in {px.mean():.0%}")

# --- FR9 regression check: tagged runners, statuses only -------------------------------------------
log(f"\n== FR9 regression check: SkillCorner-tagged cross runners ({T.height} with a position at T; 15 Dec table: 745) ==")
log(T.group_by("group").agg(pl.len().alias("runners")).sort("group"))

if NO_OUTCOMES:
    OUT_TXT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    log(f"\n--no-outcomes: stopped before reading outcomes. written: {OUT_TXT}")
    sys.exit(0)

# --- FR7 outcomes -----------------------------------------------------------------------------------
xg = pl.read_parquet(IN / "shots_xg.parquet").select("match_id", pl.col("event_id").alias("shot_id"), "xg_heldout", "header")
poss = possessions(sits["match_id"].unique().sort().to_list())
shots = shot_possessions(poss, xg)


def outcomes(df: pl.DataFrame) -> pl.DataFrame:
    """FR7 per runner: picked out, won the ball (first touch after the cross is his), his shot, xG, goal."""
    df = df.with_columns(pl.concat_str("possession_id", pl.lit(":"), pl.col("player_id").cast(pl.String)).alias("rid"))
    rows = df.select("match_id", "rid", "player_id", "team_id", "period", pl.col("t_cross").alias("t_d"))  # outcomes count from the cross
    nt = next_touch(rows, poss, NEXT_S, key="rid", who="player_id")
    sh = player_shot(rows, shots, RUNNER_SHOT_S, key="rid", who="player_id")
    return (df.join(labels.select(RKEY + ["targeted"]), on=RKEY, how="left")
            .join(nt, on=["match_id", "rid"], how="left").join(sh, on=["match_id", "rid"], how="left")
            .with_columns(pl.col("targeted").fill_null(False), pl.col("next_touch").fill_null("nobody within 5 s"),
                          (pl.col("next_touch") == "the runner").fill_null(False).alias("won_ball"),
                          pl.col("runner_shot").fill_null(False), pl.col("runner_goal").fill_null(False), pl.col("runner_xg").fill_null(0.0)))


A = outcomes(A.filter(pl.col("is_runner")))
cross_out = (sits.select(KEY + ["team_id", "period", "t_d"]).join(shots, on="match_id")
             .filter((pl.col("p_team") == pl.col("team_id")) & (pl.col("p_period") == pl.col("period"))
                     & (pl.col("frame_end") >= pl.col("t_d")) & (pl.col("frame_end") <= pl.col("t_d") + CROSS_SHOT_S * FPS))
             .group_by(KEY).agg(pl.len().alias("cross_shots"), pl.col("xg_heldout").fill_null(0).sum().alias("cross_xg"),
                                pl.col("goal").sum().alias("cross_goals")))


def table(d: pl.DataFrame, by: str) -> pl.DataFrame:
    return d.group_by(by).agg(
        pl.len().alias("runners"), pl.col("targeted").mean().round(2).alias("picked out"),
        pl.col("targeted").sum().alias("n picked"),
        pl.col("won_ball").filter(pl.col("targeted")).mean().round(2).alias("won ball | picked"),
        pl.col("runner_shot").filter(pl.col("targeted")).mean().round(2).alias("shot | picked"),
        pl.col("runner_xg").filter(pl.col("targeted")).mean().round(3).alias("xG per picked"),
        pl.col("runner_goal").filter(pl.col("targeted")).sum().alias("goals | picked"),
        pl.col("runner_goal").sum().alias("goals (all)"),
    ).sort(by)


def diff(d: pl.DataFrame, a: pl.Expr, b: pl.Expr, col: str) -> str:
    """Mean of `col` where a minus where b, with a match-bootstrap 95% CI."""
    v, g = d[col].cast(pl.Float64).to_numpy(), d["match_id"].to_numpy()
    ia, ib = d.select(a).to_series().to_numpy(), d.select(b).to_series().to_numpy()
    if ia.sum() == 0 or ib.sum() == 0:
        return "n/a"

    def stat(i: np.ndarray) -> float:
        x, y = v[i][ia[i]], v[i][ib[i]]
        return x.mean() - y.mean() if len(x) and len(y) else np.nan

    bt = match_bootstrap(v, g, stat, n=B, seed=SEED)
    return f"{v[ia].mean():.2f} vs {v[ib].mean():.2f}: {v[ia].mean() - v[ib].mean():+.2f} [{np.nanquantile(bt, .025):+.2f}, {np.nanquantile(bt, .975):+.2f}]"


unmarked, marked = pl.col("status") != "marked", pl.col("status") == "marked"
M = A.filter(IS_MAIN)
P = M.filter(pl.col("targeted"))
log("\n== FR7-FR8: what followed (main: runners at T = 1 s before, R = 4 m) ==")
log(table(M, "group"))
log(table(M, "status"))
log(f"picked-out runners {P.height}; unmarked a second before: {P.select(unmarked).to_series().mean():.0%}")
for col, lab in [("won_ball", "won the ball"), ("runner_shot", "shot"), ("runner_xg", "xG per runner")]:
    log(f"  {lab}: unmarked vs marked at T {diff(P, unmarked, marked, col)}")
PU = P.filter(unmarked)
for col, lab in [("won_ball", "won the ball"), ("runner_shot", "shot"), ("runner_xg", "xG per runner")]:
    log(f"  unmarked runners, {lab}: still free vs picked up by the cross {diff(PU, ~pl.col('marked_x'), pl.col('marked_x'), col)}")
log(f"  picked-out rate (all runners): unmarked vs marked at T {diff(M, unmarked, marked, 'targeted')}")
g_un = int(P.filter(unmarked & ~pl.col("marked_x"))["runner_goal"].sum())
log(f"  goals by picked-out runners: {int(P['runner_goal'].sum())}, of which by runners unmarked at T and still free at the cross {g_un}; "
    f"those runners are {P.select(unmarked & ~pl.col('marked_x')).to_series().mean():.0%} of picked-out runners")

log("\n== FR9 sensitivity (decides nothing): picked-out runners, won the ball, unmarked vs marked at T; unmarked: still free vs picked up ==")


def sens(lab: str, d: pl.DataFrame) -> None:
    p = d.filter(pl.col("targeted"))
    pu = p.filter(unmarked)
    log(f"{lab:38s} picked {p.height:4d}, unmarked {p.select(unmarked).to_series().mean():.0%} | {diff(p, unmarked, marked, 'won_ball')} "
        f"| still free vs picked up {diff(pu, ~pl.col('marked_x'), pl.col('marked_x'), 'won_ball')}")


sens(f"main (1.0 s, {ZONE_M:.0f} m zone, R 4 m, >= 2 m/s)", M)
for r in [3.0, 5.0]:
    sens(f"R = {r:.0f} m", M.with_columns(groups(r)))
for b in [0.7, 1.5]:
    sens(f"T = {b} s before", A.filter((pl.col("before_s") == b) & (pl.col("zone") == ZONE_M)))
for z in [5.0, 6.0, 10.0]:
    sens(f"runner zone {z:.0f} m", A.filter((pl.col("before_s") == BEFORE_S) & (pl.col("zone") == z)))
sens("runners >= 4 m/s", M.filter(pl.col("speed") >= 4))
sens("well-observed only", M.filter(pl.col("is_detected") & pl.col("near3_det").fill_null(False)))

Tt = T.join(tagged.select("match_id", "run_id", "targeted", "received", "runner_shot", "runner_xg", "runner_goal"), on=["match_id", "run_id"])
log("SkillCorner-tagged runners (15 Dec table: picked out 114 / 20 / 46 / 31 / 76, won the ball 26% / 30% / 35% / 48% / 64%):")
log(Tt.filter(pl.col("targeted")).group_by("group").agg(pl.len().alias("picked"), pl.col("received").mean().round(2).alias("won ball (SkillCorner)"),
                                                         pl.col("runner_shot").mean().round(2).alias("shot")).sort("group"))

# --- Review table: every runner unmarked a second before the cross ---------------------------------
nm = names
rev = (A.filter(IS_MAIN).join(bp, on=RKEY, how="inner")
       .join(cross_out, on=KEY, how="left").join(clock, on=KEY, how="left").join(teams, on=KEY, how="left")
       .join(nm.rename({"name": "runner"}), on=["match_id", "player_id"], how="left")
       .join(nm.rename({"player_id": "def_id", "name": "best_placed_defender"}), on=["match_id", "def_id"], how="left")
       .with_columns(pl.col("cross_shots", "cross_goals").fill_null(0), pl.col("cross_xg").fill_null(0.0))
       .sort(KEY + ["player_id"]))
rev.write_parquet(IN / "free_runners_review.parquet")
M.write_parquet(IN / "free_runners.parquet")
out = rev.select(
    "match_id", pl.col("time_end").alias("clock"), pl.col("t_d").alias("frame_T"), pl.col("t_cross").alias("frame_cross"), "possession_id",
    "crossing_team", "defending_team", "runner", pl.col("speed").round(1).alias("speed_ms"), pl.col("status").alias("status_T"),
    pl.col("gs_d").round(1).alias("goal_side_m_T"), pl.col("near_d").round(1).alias("nearest_m_T"),
    pl.when(pl.col("marked_x")).then(pl.lit("picked up")).otherwise(pl.lit("still free")).alias("at_cross"),
    "best_placed_defender", "instruction", "leave_man", pl.col("shift").round(1).alias("course_change_m"),
    pl.col("shift_pct").round(2).alias("course_change_larger_than_share"),
    pl.col("targeted").alias("picked_out"), "won_ball", "runner_shot", pl.col("runner_xg").round(3), "runner_goal",
    "cross_shots", pl.col("cross_xg").round(3), "cross_goals",
    (pl.col("is_detected") & pl.col("near3_det").fill_null(False)).alias("well_observed"),
)
out.write_csv(OUT_TABLE)
OUT_TXT.write_text("\n".join(lines) + "\n", encoding="utf-8")
log(f"\nwritten: {OUT_TXT}, {OUT_TABLE} ({out.height} rows), {IN / 'free_runners.parquet'}, {IN / 'free_runners_review.parquet'}")
