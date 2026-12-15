"""Danger a second before the cross (DS1-DS8, written 2026-12-15 in notes/crosses_definitions.md). EXPLORATORY.

The earlier approach (threat ranking PC3, danger AO2, optimiser AO5) with every decision taken from the picture a
second before the cross (T = t_d - 1 s): threat at T (DS2), where each attacker will be when the ball arrives (DS3),
danger (DS4), what is left open if every defender carries on, the best single and coordinated changes within reach
(DS5), and each defender's own man (DS6). Then what followed (DS7) and sensitivity (DS8). `--no-outcomes` stops
before reading shots, xG or goals (the threat model uses who was picked out, as PC3).
Needs 03 (S_situations, S_runs, shots_xg). Run from the repo root:
    PYTHONPATH=. python notebooks/17_danger_before.py [--no-outcomes]
"""
import sys

import numpy as np
import polars as pl

from src.data.loading import FPS, PROCESSED_DIR, load_events, load_match_meta, load_players, load_tracking
from src.features.crosses import delivery_positions, possessions, run_features, shot_possessions
from src.features.free_runners import (AHEAD_S, BEFORE_S, RUN_SPEED, ZONE_M, at_cross, attackers_at, best_plans, defenders_at,
                                       his_man, lens_nearest, moment, momentum_deviation, positions_at, spot_xg)
from src.features.priority import RADIUS_M, candidate_coverage, candidate_defender_pairs, target_labels
from src.models.arrival import arrival_design
from src.models.logistic import auc, lomo_predict, match_bootstrap

IN = PROCESSED_DIR / "crosses"
OUT_TXT = PROCESSED_DIR / "danger_before_output.txt"
OUT_TABLE = PROCESSED_DIR / "danger_before_review.csv"
NO_OUTCOMES = "--no-outcomes" in sys.argv
FEATURES = ["runner_x", "runner_y_rel", "crosser_x", "crosser_y_abs", "n_cand", "speed", "closing_speed"]  # PC3
L2, B, SEED = 1.0, 2000, 0
FLIGHT_S = 1.2  # AO2: median ball flight
HORIZON = BEFORE_S + FLIGHT_S  # DS3: from T to the ball's arrival
CROSS_SHOT_S = 10
KEY = ["match_id", "possession_id"]

lines: list[str] = []


def log(*parts: object) -> None:
    line = " ".join(str(p) for p in parts)
    print(line)
    lines.append(line)


sits = pl.read_parquet(IN / "S_situations.parquet").filter((pl.col("phase") != "set_play") & (pl.col("end_type") == "pass"))
assert sits.height == 482, sits.height
s_runs = pl.read_parquet(IN / "S_runs.parquet")
shots_geo = pl.read_parquet(IN / "shots_xg.parquet").select("match_id", "dist", "angle", "goal")

att, dfs, men, labels, names, clock, teams = [], [], [], [], [], [], []
gs1 = pl.DataFrame(schema={"run_id": pl.String, "gs1_id": pl.Int64})
for mid in sits["match_id"].unique().sort().to_list():
    meta, players, ev, trk = load_match_meta(mid), load_players(mid), load_events(mid), load_tracking(mid)
    cm = sits.filter(pl.col("match_id") == mid).select("possession_id", "t_d", "team_id", "period", "carrier_id")
    ct = moment(cm, BEFORE_S)
    # DS1-DS2: attackers at T (running or standing) and PC3's features computed at T
    a = (attackers_at(ct, trk, players, meta, zone=ZONE_M).filter(pl.col("x").is_not_null())
         .rename({"speed": "speed_fr", "closing_speed": "closing_fr"})
         .with_columns(pl.concat_str("possession_id", pl.lit(":"), pl.col("player_id").cast(pl.String)).alias("run_id"),
                       pl.col("player_id").alias("runner_id")))
    a = (a.join(delivery_positions(a, trk, meta), on="run_id", how="left")
         .join(run_features(a, trk, gs1, meta).select("run_id", "speed", "closing_speed"), on="run_id", how="left"))
    # DS3: positions for the arrival model (0.5 s and 1.0 s before T; target 1.2 s after the cross) and at the cross
    a = positions_at(a, trk, "player_id", -5, "m5")
    a = positions_at(a, trk, "player_id", -10, "m10")
    a = positions_at(a, trk, "player_id", int(round(FLIGHT_S * FPS)), "f", frame_col="t_cross")
    a = a.join(at_cross(a, trk).select("possession_id", "player_id", pl.col("x").alias("xc"), pl.col("y").alias("yc")),
               on=["possession_id", "player_id"], how="left")
    pr = candidate_defender_pairs(a, trk, players, meta)
    a = a.join(candidate_coverage(pr).select("possession_id", "player_id", "gs_d", "near3_det"), on=["possession_id", "player_id"], how="left")
    att.append(a.with_columns(pl.lit(mid).alias("match_id"), pl.lit(meta["pitch_length"] / 2).alias("half")))
    dfs.append(defenders_at(ct, trk, players, meta).with_columns(pl.lit(mid).alias("match_id")))
    men.append(his_man(pr).with_columns(pl.lit(mid).alias("match_id")))
    labels.append(target_labels(ev, s_runs.filter(pl.col("match_id") == mid), cm["possession_id"]).with_columns(pl.lit(mid).alias("match_id")))
    names.append(pl.DataFrame([{"match_id": mid, "player_id": q["id"], "name": q["short_name"]} for q in meta["players"]]))
    clock.append(ev.filter(pl.col("event_type") == "player_possession").select(pl.lit(mid).alias("match_id"), pl.col("event_id").alias("possession_id"), "time_end"))
    home, away = meta["home_team"], meta["away_team"]
    teams.append(cm.select(pl.lit(mid).alias("match_id"), "possession_id",
                           pl.when(pl.col("team_id") == home["id"]).then(pl.lit(home["short_name"])).otherwise(pl.lit(away["short_name"])).alias("crossing_team"),
                           pl.when(pl.col("team_id") == home["id"]).then(pl.lit(away["short_name"])).otherwise(pl.lit(home["short_name"])).alias("defending_team")))

A = pl.concat(att, how="diagonal_relaxed")
DEF = pl.concat(dfs, how="diagonal_relaxed")
MEN = pl.concat(men)
labels, names, clock, teams = pl.concat(labels), pl.concat(names), pl.concat(clock), pl.concat(teams)
A = (A.join(labels.select(KEY + ["player_id", "targeted"]), on=KEY + ["player_id"], how="left")
     .with_columns(pl.col("targeted").fill_null(False), pl.len().over(KEY).cast(pl.Float64).alias("n_cand"))
     .with_columns(pl.any_horizontal(pl.col(FEATURES).is_null()).alias("missing")))

pl.Config.set_tbl_hide_dataframe_shape(True)
pl.Config.set_tbl_hide_column_data_types(True)
pl.Config.set_tbl_width_chars(250)
pl.Config.set_tbl_cols(20)
pl.Config.set_tbl_rows(40)
log("# Danger a second before the cross (DS1-DS8), EXPLORATORY: all 20 matches")

# --- DS1-DS2: sample and threat at T ----------------------------------------------------------------
checked = A.group_by(KEY).agg(pl.col("missing").any()).filter(~pl.col("missing")).select(KEY)
AC = A.join(checked, on=KEY, how="semi").sort(KEY + ["player_id"])
dspeed = (AC["speed"] - AC["speed_fr"]).abs().max()
log(f"\n== DS1-DS2: attackers in or within {ZONE_M:.0f} m of the box {BEFORE_S:.0f} s before the cross ==")
log(f"crosses {sits.height}; with >= 1 attacker {A.select(KEY).unique().height}; attackers {A.height}; with a missing feature "
    f"{int(A['missing'].sum())} -> checked crosses {checked.height} ({AC.height} attackers; runners {int(AC['is_runner'].fill_null(False).sum())}, "
    f"standing or slower {AC.height - int(AC['is_runner'].fill_null(False).sum())}); speed check vs step 16 (max abs diff) {dspeed:.2e}")
X, y, g = AC.select(FEATURES).to_numpy(), AC["targeted"].to_numpy().astype(float), AC["match_id"].to_numpy()
AC = AC.with_columns(pl.Series("threat", lomo_predict(X, y, g, L2)))
one = AC.group_by(KEY).agg(pl.col("targeted").sum().alias("nt")).filter(pl.col("nt") == 1).select(KEY)
top = (AC.join(one, on=KEY, how="semi").sort("threat", descending=True).group_by(KEY, maintain_order=True).first())
chance = AC.join(one, on=KEY, how="semi").group_by(KEY).agg((1 / pl.len()).alias("c"))["c"].mean()
log(f"threat model at T (held out by match): AUC {auc(y, AC['threat'].to_numpy()):.3f}; top threat is the picked-out attacker in "
    f"{top['targeted'].mean():.1%} of {top.height} crosses with exactly one (chance {chance:.1%}); top threat is a runner "
    f"{AC.sort('threat', descending=True).group_by(KEY, maintain_order=True).first()['is_runner'].fill_null(False).mean():.0%}")

# --- DS3: arrival point -----------------------------------------------------------------------------
AC = AC.with_columns((pl.col("goal_x") / pl.col("half")).alias("s"),
                     (pl.col("runner_y_rel") / pl.col("y_att")).sign().fill_nan(1.0).fill_null(1.0).replace(0.0, 1.0).alias("side"))
s, side, half = AC["s"].to_numpy(), AC["side"].to_numpy(), AC["half"].to_numpy()


def att_frame(px: str, py: str) -> np.ndarray:
    return np.c_[AC[px].cast(pl.Float64).to_numpy() * s, AC[py].cast(pl.Float64).to_numpy() * s * side]


p0, m5, m10, fut = att_frame("x", "y"), att_frame("m5x", "m5y"), att_frame("m10x", "m10y"), att_frame("fx", "fy")
F = arrival_design(p0[:, 0], p0[:, 1], (p0 - m5) / 0.5, (m5 - m10) / 0.5, half, AC["crosser_x"].to_numpy(), AC["crosser_y_abs"].to_numpy())
has_f, has_y = ~np.isnan(F).any(1), ~np.isnan(fut).any(1)
disp = np.full((len(AC), 2), np.nan)
for gi in np.unique(g):  # fit on other matches' complete rows, predict this match's rows with features
    tr, te = (g != gi) & has_f & has_y, (g == gi) & has_f
    beta, *_ = np.linalg.lstsq(F[tr], fut[tr] - p0[tr], rcond=None)
    disp[te] = F[te] @ beta
v = att_frame("vx", "vy")
straight = np.where(np.isnan(v).any(1)[:, None], p0, p0 + v * HORIZON)
arr = np.where(has_f[:, None], p0 + disp, straight)
err = {k: np.hypot(*(q - fut)[has_y].T) for k, q in [("model", arr), ("straight line", straight), ("standing still", p0)]}
log(f"\n== DS3: where he will be when the ball arrives ({HORIZON:.1f} s after T) ==")
log(f"model features {has_f.mean():.0%} of attackers (others: straight line {(~has_f & ~np.isnan(v).any(1)).sum()}, position at T "
    f"{(~has_f & np.isnan(v).any(1)).sum()}); error vs actual position (n = {has_y.sum()}): "
    + "; ".join(f"{k} median {np.median(e):.2f} m, p90 {np.quantile(e, .9):.2f}" for k, e in err.items()))

# --- DS4: danger --------------------------------------------------------------------------------------
AC = AC.with_columns(pl.Series("arr_x", arr[:, 0]), pl.Series("arr_y", arr[:, 1]),
                     pl.Series("spot_xg", spot_xg(arr[:, 0], arr[:, 1], half, g, shots_geo)),
                     pl.Series("spot_xg_sl", spot_xg(straight[:, 0], straight[:, 1], half, g, shots_geo)))
AC = AC.with_columns((pl.col("threat") * pl.col("spot_xg")).alias("danger"), (pl.col("threat") * pl.col("spot_xg_sl")).alias("danger_sl"))
topd = AC.sort("danger", descending=True).group_by(KEY, maintain_order=True).first()
topt = AC.sort("threat", descending=True).group_by(KEY, maintain_order=True).first()
log(f"\n== DS4: danger = chance of being picked out x spot xG where he will arrive ==")
log(f"spot xG median {AC['spot_xg'].median():.3f} (p90 {AC['spot_xg'].quantile(.9):.3f}); danger per cross median "
    f"{AC.group_by(KEY).agg(pl.col('danger').sum())['danger'].median():.3f}; top danger = top threat in "
    f"{(topd.select(KEY + ['player_id']).join(topt.select(KEY + [pl.col('player_id').alias('t')]), on=KEY).select(pl.col('player_id') == pl.col('t')).to_series().mean()):.0%} "
    f"of crosses; top danger is a runner {topd['is_runner'].fill_null(False).mean():.0%}, standing or slower "
    f"{1 - topd['is_runner'].fill_null(False).mean():.0%}")

# --- DS5: plans -----------------------------------------------------------------------------------------
devs = np.sort(momentum_deviation(DEF))
reach95, reach99 = float(np.quantile(devs, .95)), float(np.quantile(devs, .99))
att_by = {k: d for k, d in AC.partition_by(KEY, as_dict=True).items()}
def_by = {k: d for k, d in DEF.filter(pl.col("x").is_not_null()).partition_by(KEY, as_dict=True).items()}
man_by = {(m, p, dd): (mm, md) for m, p, dd, mm, md in MEN.select(KEY + ["def_id", "man_id", "man_d"]).iter_rows()}
speed_of = {(m, p, q): sp for m, p, q, sp in AC.select(KEY + ["player_id", "speed"]).iter_rows()}
danger_of = {(m, p, q): dg for m, p, q, dg in AC.select(KEY + ["player_id", "danger"]).iter_rows()}


def lens_matrix(pts: np.ndarray, head: np.ndarray, goal: np.ndarray, radius: float) -> tuple[np.ndarray, np.ndarray]:
    """Course change (n_pts, n_att) from each point to each attacker's lens, and the nearest lens points."""
    n, k = len(pts), len(head)
    dist, spot = lens_nearest(np.repeat(pts, k, 0), np.tile(head, (n, 1)), np.tile(goal, (n * k, 1)), radius)
    return dist.reshape(n, k), spot.reshape(n, k, 2)


def plans(danger_col: str, rho: float, radius: float) -> pl.DataFrame:
    """DS5 for every checked cross: uncovered danger if everyone carries on, with the best single and coordinated changes."""
    rows = []
    for key, at_ in att_by.items():
        mid, pid = key
        head = at_.select(pl.col("x") + pl.col("vx").fill_null(0.0) * AHEAD_S, pl.col("y") + pl.col("vy").fill_null(0.0) * AHEAD_S).to_numpy()
        goal = np.array([at_["goal_x"][0], 0.0])
        dang = at_[danger_col].to_numpy()
        ids = at_["player_id"].to_list()
        dd = def_by.get(key)
        if dd is None or dd.height == 0:
            cover, mov, shift, spots, dids = np.zeros((0, len(ids)), bool), np.zeros(0, bool), np.zeros((0, len(ids))), np.zeros((0, len(ids), 2)), []
            nx = ny = np.zeros(0)
        else:
            carry = dd.select(pl.coalesce("mx", "x"), pl.coalesce("my", "y")).to_numpy()
            cover = lens_matrix(carry, head, goal, radius)[0] <= 1e-9
            mov = dd["movable"].to_numpy()
            shift, spots = lens_matrix(carry[mov], head, goal, radius)
            dids = dd["def_id"].to_list()
            nx, ny = dd["nx"].to_numpy(), dd["ny"].to_numpy()
        res = best_plans(dang, cover[~mov].any(0) if len(mov) else np.zeros(len(ids), bool), cover[mov], shift, rho)
        covered = (cover.any(0) if len(mov) else np.zeros(len(ids), bool))
        it, idg = int(np.argmax(at_["threat"].to_numpy())), int(np.argmax(dang))
        row = dict(match_id=mid, possession_id=pid, D=float(dang.sum()), U_carry=res["U_actual"], U_single=res["U_single"],
                   U_coord=res["U_coord"], n_combos=res["n_combos"], n_att=len(ids), n_mov=int(mov.sum()),
                   top_threat_id=ids[it], top_danger_id=ids[idg], top_danger_covered=bool(covered[idg]),
                   n_moves_coord=None if res["moves_coord"] is None else len(res["moves_coord"]))
        if res["moves_single"]:
            i, j, sh = res["moves_single"][0]
            di = [d for d, m in zip(dids, mov) if m][i]
            dfull = dids.index(di)
            aid = ids[j]
            man, man_d = man_by.get((mid, pid, di), (None, None))
            # did it happen? that defender goal-side within R of that attacker at the cross (positions only)
            ax, ay = at_["xc"][j], at_["yc"][j]
            happened = None
            if ax is not None and nx[dfull] is not None and not np.isnan(nx[dfull]):
                happened = bool(np.hypot(nx[dfull] - ax, ny[dfull] - ay) <= radius
                                and np.hypot(nx[dfull] - goal[0], ny[dfull]) < np.hypot(ax - goal[0], ay))
            ddx, ddy, tx_, ty_ = dd["x"][dfull], dd["y"][dfull], at_["x"][j], at_["y"][j]
            row |= dict(move_def_d=float(np.hypot(ddx - tx_, ddy - ty_)),
                        move_def_gs=bool(np.hypot(ddx - goal[0], ddy) < np.hypot(tx_ - goal[0], ty_)))
            row |= dict(move_def=di, move_att=aid, move_shift=sh, move_spot_x=float(spots[i, j, 0]), move_spot_y=float(spots[i, j, 1]),
                        move_att_runner=bool(speed_of.get((mid, pid, aid)) is not None and speed_of[(mid, pid, aid)] >= RUN_SPEED),
                        man_id=man, man_d=man_d, leaves_man=man is not None and man != aid,
                        man_standing=None if man is None else bool((speed_of.get((mid, pid, man)) or 0.0) < RUN_SPEED),
                        man_danger=None if man is None else danger_of.get((mid, pid, man)), move_happened=happened)
        rows.append(row)
    return pl.DataFrame(rows, infer_schema_length=None)


def shares(r: pl.DataFrame) -> str:
    c = r.filter(pl.col("U_coord").is_not_null())
    return (f"carry on {r['U_carry'].sum() / r['D'].sum():.0%} -> one change {r['U_single'].sum() / r['D'].sum():.0%} -> coordinated "
            f"{c['U_coord'].sum() / c['D'].sum():.0%} (coordinated on {c.height} of {r.height} crosses); one change helps in "
            f"{(r['U_single'] < r['U_carry'] - 1e-12).mean():.0%} of crosses")


P = plans("danger", reach95, RADIUS_M)
mv = P.filter(pl.col("move_def").is_not_null())
pct = lambda sh: float(np.searchsorted(devs, sh) / len(devs))  # noqa: E731
log(f"\n== DS5: danger left open (share of total danger), reach p95 {reach95:.2f} m (p99 {reach99:.2f}) ==")
log(shares(P))
log(f"suggested single moves {mv.height}: course change median {mv['move_shift'].median():.2f} m (bigger than "
    f"{pct(mv['move_shift'].median()):.0%} of observed changes); target is a runner {mv['move_att_runner'].mean():.0%}; "
    f"the target is the top-danger attacker {(mv['move_att'] == mv['top_danger_id']).mean():.0%}; top danger covered if everyone carries on "
    f"{P['top_danger_covered'].mean():.0%} of crosses")
log(f"did the suggested move happen (that defender goal-side within 4 m of that attacker at the cross; positions only): "
    f"{mv['move_happened'].drop_nulls().mean():.0%} of {mv['move_happened'].drop_nulls().len()}")

# --- DS6: his man -----------------------------------------------------------------------------------------
lv = mv.filter(pl.col("leaves_man"))
log(f"\n== DS6: his man (nearest attacker he is goal-side of within 8 m at T) ==")
log(f"defenders with a man at T: {MEN.height} of {DEF.filter(pl.col('x').is_not_null()).height}; moving defender has a man "
    f"{mv['man_id'].is_not_null().mean():.0%}; his man is the target {(mv['man_id'] == mv['move_att']).fill_null(False).mean():.0%}; "
    f"he leaves his man for another attacker {lv.height} of {mv.height} ({lv.height / max(mv.height, 1):.0%})")
if lv.height:
    nxt = lv.filter((pl.col("move_def_d") <= RADIUS_M) & ~pl.col("move_def_gs"))
    log(f"  of these, {nxt.height} are already within {RADIUS_M:.0f} m of the target but on the wrong side (his 'man' by DS6 is someone else he is "
        f"goal-side of): the change is to get goal-side, not to switch; real switches {lv.height - nxt.height} (post-hoc split, added after the "
        f"first run, descriptive)")
    tgt_d = lv.join(AC.select(KEY + [pl.col("player_id").alias("move_att"), pl.col("danger").alias("tgt_danger")]), on=KEY + ["move_att"])
    log(f"  when he leaves his man: his man is standing {lv['man_standing'].mean():.0%}; the target is a runner {lv['move_att_runner'].mean():.0%}; "
        f"target more dangerous than his man {(tgt_d['tgt_danger'] > tgt_d['man_danger']).mean():.0%} (median danger "
        f"{tgt_d['tgt_danger'].median():.3f} vs {tgt_d['man_danger'].median():.3f})")

# --- DS8 sensitivity (no outcomes) ----------------------------------------------------------------------------
log("\n== DS8 sensitivity (decides nothing): share of danger left open ==")
wo_keys = AC.group_by(KEY).agg((pl.col("is_detected") & pl.col("near3_det").fill_null(False)).all().alias("wo")).filter(pl.col("wo")).select(KEY)
SENS = {"straight-line arrival": plans("danger_sl", reach95, RADIUS_M), "reach p99": plans("danger", reach99, RADIUS_M),
        "R = 3 m": plans("danger", reach95, 3.0), "R = 5 m": plans("danger", reach95, 5.0),
        f"well-observed crosses ({wo_keys.height})": P.join(wo_keys, on=KEY, how="semi")}
for lab, r in SENS.items():
    log(f"{lab:32s} {shares(r)}")

AC.write_parquet(IN / "danger_attackers.parquet")  # no outcomes in these two
P.write_parquet(IN / "danger_plans.parquet")
MEN.write_parquet(IN / "danger_men.parquet")
if NO_OUTCOMES:
    OUT_TXT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    log(f"\n--no-outcomes: stopped before reading shots, xG or goals. written: {OUT_TXT}")
    sys.exit(0)

# --- DS7 outcomes ---------------------------------------------------------------------------------------------
xg = pl.read_parquet(IN / "shots_xg.parquet").select("match_id", pl.col("event_id").alias("shot_id"), "xg_heldout", "header")
shots = shot_possessions(possessions(sits["match_id"].unique().sort().to_list()), xg)
cross_out = (sits.select(KEY + ["team_id", "period", "t_d"]).join(shots, on="match_id")
             .filter((pl.col("p_team") == pl.col("team_id")) & (pl.col("p_period") == pl.col("period"))
                     & (pl.col("frame_end") >= pl.col("t_d")) & (pl.col("frame_end") <= pl.col("t_d") + CROSS_SHOT_S * FPS))
             .group_by(KEY).agg(pl.len().alias("cross_shots"), pl.col("xg_heldout").fill_null(0).sum().alias("cross_xg"),
                                pl.col("goal").sum().alias("cross_goals")))
P = P.join(cross_out, on=KEY, how="left").with_columns(pl.col("cross_shots", "cross_goals").fill_null(0), pl.col("cross_xg").fill_null(0.0),
                                                       (pl.col("U_carry") / pl.col("D")).alias("open_share"))


def diff(d: pl.DataFrame, a: pl.Expr, b: pl.Expr, col: str = "cross_xg") -> str:
    """Mean of `col` where a minus where b, with a match-bootstrap 95% CI."""
    v, gr = d[col].cast(pl.Float64).to_numpy(), d["match_id"].to_numpy()
    ia, ib = d.select(a).to_series().to_numpy(), d.select(b).to_series().to_numpy()

    def stat(i: np.ndarray) -> float:
        x, z = v[i][ia[i]], v[i][ib[i]]
        return x.mean() - z.mean() if len(x) and len(z) else np.nan

    bt = match_bootstrap(v, gr, stat, n=B, seed=SEED)
    return (f"{v[ia].mean():.3f} (n = {ia.sum()}) vs {v[ib].mean():.3f} (n = {ib.sum()}): {v[ia].mean() - v[ib].mean():+.3f} "
            f"[{np.nanquantile(bt, .025):+.3f}, {np.nanquantile(bt, .975):+.3f}]")


log(f"\n== DS7: what followed (xG within {CROSS_SHOT_S} s per cross, held-out xG) ==")
med_s, med_u = P["open_share"].median(), P["U_carry"].median()
log(f"primary: share of danger left open if everyone carries on, above vs at or below the median ({med_s:.0%}): "
    f"{diff(P, pl.col('open_share') > med_s, pl.col('open_share') <= med_s)}")
log(f"secondary: danger left open (danger units), above vs at or below the median ({med_u:.3f}): "
    f"{diff(P, pl.col('U_carry') > med_u, pl.col('U_carry') <= med_u)}")
log(f"secondary: top-danger attacker not covered vs covered if everyone carries on: "
    f"{diff(P, ~pl.col('top_danger_covered'), pl.col('top_danger_covered'))}")
log(f"descriptive: one change would lower the danger left open vs not: "
    f"{diff(P, pl.col('U_single') < pl.col('U_carry') - 1e-12, pl.col('U_single') >= pl.col('U_carry') - 1e-12)}")
log("DS8 sensitivity of the primary (decides nothing):")
for lab, r in SENS.items():
    r = r.join(cross_out, on=KEY, how="left").with_columns(pl.col("cross_xg").fill_null(0.0), (pl.col("U_carry") / pl.col("D")).alias("open_share"))
    m = r["open_share"].median()
    log(f"  {lab:32s} {diff(r, pl.col('open_share') > m, pl.col('open_share') <= m)}")
med_d = P["D"].median()
P = P.with_columns((pl.col("D") > med_d).alias("high_D"))
log(f"post-hoc (added after the outcomes were seen; is it just how much danger there is?): total danger above vs at or below the median "
    f"({med_d:.3f}): {diff(P, pl.col('high_D'), ~pl.col('high_D'))}")
for hd, lab in [(False, "low"), (True, "high")]:
    r = P.filter(pl.col("high_D") == hd)
    m = r["open_share"].median()
    log(f"  primary within {lab} total danger (n = {r.height}): {diff(r, pl.col('open_share') > m, pl.col('open_share') <= m)}")
mvo = P.filter(pl.col("move_def").is_not_null()).with_columns(
    pl.when(~pl.col("leaves_man")).then(pl.lit("tighten on his own man or no man"))
    .when((pl.col("move_def_d") <= RADIUS_M) & ~pl.col("move_def_gs")).then(pl.lit("next to him, wrong side"))
    .otherwise(pl.lit("real switch")).alias("kind"))
log("descriptive, crosses with a suggested move (counts only):")
log(mvo.group_by(pl.col("kind").alias("suggested move"), pl.col("move_happened").alias("move happened")).agg(
    pl.len().alias("crosses"), pl.col("cross_shots").sum().alias("shots"), pl.col("cross_xg").sum().round(2).alias("xG"),
    pl.col("cross_goals").sum().alias("goals"), pl.col("cross_xg").mean().round(3).alias("xG per cross")).sort("suggested move", "move happened"))

# --- Review table: one row per checked cross ---------------------------------------------------------------
nm = names
rev = (P.join(clock, on=KEY, how="left").join(teams, on=KEY, how="left")
       .join(sits.select("match_id", "possession_id", pl.col("t_d").alias("frame_cross")), on=KEY, how="left")
       .join(nm.rename({"player_id": "top_threat_id", "name": "top_threat"}), on=["match_id", "top_threat_id"], how="left")
       .join(nm.rename({"player_id": "top_danger_id", "name": "top_danger"}), on=["match_id", "top_danger_id"], how="left")
       .join(nm.rename({"player_id": "move_def", "name": "move_defender"}), on=["match_id", "move_def"], how="left")
       .join(nm.rename({"player_id": "move_att", "name": "move_attacker"}), on=["match_id", "move_att"], how="left")
       .join(nm.rename({"player_id": "man_id", "name": "his_man"}), on=["match_id", "man_id"], how="left")
       .sort(KEY))
rev.write_parquet(IN / "danger_crosses.parquet")
out = rev.select(
    "match_id", pl.col("time_end").alias("clock"), (pl.col("frame_cross") - int(BEFORE_S * FPS)).alias("frame_T"), "frame_cross",
    "possession_id", "crossing_team", "defending_team", pl.col("D").round(3).alias("danger_total"),
    pl.col("open_share").round(2).alias("danger_left_open_share"), (pl.col("U_single") / pl.col("D")).round(2).alias("after_one_change_share"),
    "top_threat", "top_danger", "top_danger_covered", "move_defender", "move_attacker", pl.col("move_shift").round(1).alias("course_change_m"),
    "his_man", "leaves_man", pl.col("move_def_d").round(1).alias("defender_to_target_m"), pl.col("move_def_gs").alias("defender_goal_side"),
    "man_standing", "move_happened", "cross_shots", pl.col("cross_xg").round(3), "cross_goals",
)
out.write_csv(OUT_TABLE)
OUT_TXT.write_text("\n".join(lines) + "\n", encoding="utf-8")
log(f"\nwritten: {OUT_TXT}, {OUT_TABLE} ({out.height} rows), {IN / 'danger_crosses.parquet'}, {IN / 'danger_attackers.parquet'}, "
    f"{IN / 'danger_plans.parquet'}, {IN / 'danger_men.parquet'}")
