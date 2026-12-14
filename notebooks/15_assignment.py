"""Assignment optimiser (AO1-AO8, pre-registered 2026-12-14 in notes/crosses_definitions.md). EXPLORATORY: all 20 matches.

For each priority-check cross: how dangerous was each attacker (chance of being picked out x spot xG where he
will arrive), whom did the defenders actually cover at the cross, and how much danger could the best single
change (Level 1) and the best coordinated change (Level 2) have covered, using only shifts defenders really make
in the last second (momentum path + observed deviation). Outcomes are shown alongside, not as evidence.
Needs 03 (shots_xg, S_runs) and 11 (priority_crosses, priority_candidates). Run from the repo root:
    PYTHONPATH=. python notebooks/15_assignment.py
"""
import numpy as np
import polars as pl

from src.data.loading import PROCESSED_DIR, load_events, load_match_meta, load_players, load_tracking
from src.features.assignment import best_plans, lens_nearest
from src.features.crosses import attack_sign_expr
from src.features.priority import RADIUS_M
from src.models.arrival import arrival_design, lomo_displacement
from src.models.logistic import fit_logistic, match_bootstrap, predict_logistic
from src.models.xg import goal_angle

IN = PROCESSED_DIR / "crosses"
OUT_TXT = PROCESSED_DIR / "assignment_output.txt"
OUT_TABLE = PROCESSED_DIR / "assignment_suggestions.csv"
FIXED_M, MOVABLE_GOAL_M, FLIGHT, VEL = 5.0, 30.0, 12, 3  # m, m, frames (1.2 s), frames (0.3 s)
WINDOWS = {"1.0 s": 10, "1.5 s": 15}  # decision window in frames
B, SEED = 2000, 0
KEY = ["match_id", "possession_id"]

lines: list[str] = []


def log(*parts: object) -> None:
    line = " ".join(str(p) for p in parts)
    print(line)
    lines.append(line)


def at(df: pl.DataFrame, trk: pl.DataFrame, who: str, off: int, pre: str) -> pl.DataFrame:
    """Join the position of `who` at frame t_d + off as {pre}x, {pre}y, {pre}det."""
    pos = trk.select((pl.col("frame") - off).alias("t_d"), pl.col("player_id").alias(who), pl.col("x").alias(f"{pre}x"),
                     pl.col("y").alias(f"{pre}y"), pl.col("is_detected").alias(f"{pre}det"))
    return df.join(pos, on=["t_d", who], how="left")


crosses = pl.read_parquet(IN / "priority_crosses.parquet")
cands = pl.read_parquet(IN / "priority_candidates.parquet")
s_runs = pl.read_parquet(IN / "S_runs.parquet")
shots = pl.read_parquet(IN / "shots_xg.parquet")

att_rows, def_rows, xt_rows, names, clock, halves = [], [], [], [], [], {}
for mid in crosses["match_id"].unique().sort().to_list():
    meta, players, ev, trk = load_match_meta(mid), load_players(mid), load_events(mid), load_tracking(mid)
    halves[mid] = meta["pitch_length"] / 2
    cm = crosses.filter(pl.col("match_id") == mid).select(KEY + ["t_d", "team_id", "period", "carrier_id"]).with_columns(
        attack_sign_expr(meta).alias("sign"))
    # attackers: positions 0.5 s and 1.0 s before (arrival features) and 1.2 s after (arrival model target)
    a = cands.filter(pl.col("match_id") == mid).join(cm.select(KEY + ["sign"]), on=KEY)
    for off, pre in [(-5, "m5"), (-10, "m10"), (FLIGHT, "f")]:
        a = at(a, trk, "player_id", off, pre)
    att_rows.append(a)
    # defenders: every outfield player of the defending team, at t_d and at the decision windows
    d = cm.join(players.filter(pl.col("role") != "GK").select(pl.col("player_id").alias("def_id"), pl.col("team_id").alias("dteam")),
                how="cross").filter(pl.col("dteam") != pl.col("team_id"))
    d = at(d, trk, "def_id", 0, "p0")
    for w in WINDOWS.values():
        d = at(at(d, trk, "def_id", -w, f"w{w}_"), trk, "def_id", -w - VEL, f"w{w}v_")
        d = at(d, trk, "carrier_id", -w, f"c{w}_")
    def_rows.append(d.with_columns(pl.lit(halves[mid]).alias("half")))
    po = ev.filter(pl.col("event_type") == "passing_option").select(
        pl.col("associated_player_possession_event_id").alias("possession_id"), "player_id", "xthreat")
    xt_rows.append(pl.concat([po, s_runs.filter(pl.col("match_id") == mid).select("possession_id", pl.col("runner_id").alias("player_id"), "xthreat")])
                   .group_by("possession_id", "player_id").agg(pl.col("xthreat").max()).with_columns(pl.lit(mid).alias("match_id")))
    names.append(pl.DataFrame([{"match_id": mid, "player_id": q["id"], "name": q["short_name"]} for q in meta["players"]]))
    clock.append(ev.filter(pl.col("event_type") == "player_possession").select(pl.lit(mid).alias("match_id"), pl.col("event_id").alias("possession_id"), "time_end"))

A = pl.concat(att_rows, how="diagonal_relaxed").sort(KEY + ["player_id"])
D = pl.concat(def_rows, how="diagonal_relaxed")
XT = pl.concat(xt_rows, how="diagonal_relaxed").with_columns(pl.col("match_id").cast(A["match_id"].dtype))
names, clock = pl.concat(names), pl.concat(clock)

pl.Config.set_tbl_hide_dataframe_shape(True)
pl.Config.set_tbl_hide_column_data_types(True)
pl.Config.set_tbl_width_chars(250)
pl.Config.set_tbl_cols(20)
log("# Assignment optimiser (AO1-AO8), EXPLORATORY: all 20 matches")

# --- AO3 calibration: deviation from the momentum point, per decision window (no outcomes) --------
half_d = D["half"].to_numpy()
sign_d = D["sign"].to_numpy()
p0 = D.select("p0x", "p0y").to_numpy()
calib = {}
for label, w in WINDOWS.items():
    pw, pv = D.select(f"w{w}_x", f"w{w}_y").to_numpy(), D.select(f"w{w}v_x", f"w{w}v_y").to_numpy()
    mom = pw + (pw - pv) / (VEL / 10) * (w / 10)
    dgoal = np.hypot(half_d - pw[:, 0] * sign_d, pw[:, 1])
    ok = (D[f"w{w}_det"].fill_null(False) & D[f"w{w}v_det"].fill_null(False) & D["p0det"].fill_null(False)).to_numpy() & (dgoal <= MOVABLE_GOAL_M)
    dev = np.linalg.norm(p0 - mom, axis=1)[ok]
    calib[label] = dict(mom=mom, dgoal=dgoal, rho95=float(np.quantile(dev, .95)), rho99=float(np.quantile(dev, .99)), dev=np.sort(dev))
    log(f"calibration {label}: {ok.sum()} defender-moments; deviation from momentum point median {np.median(dev):.2f} m, "
        f"p95 {calib[label]['rho95']:.2f}, p99 {calib[label]['rho99']:.2f}")
DEV_SORTED = calib["1.0 s"]["dev"]

# --- AO2 danger: chance of being picked out x spot xG where he will arrive ----------------------
A = A.with_columns(
    pl.col("match_id").replace_strict(halves, return_dtype=pl.Float64).alias("half"),
    (pl.col("runner_y_rel") / pl.col("y_att")).sign().fill_nan(1.0).fill_null(1.0).alias("side"),
)
for pre in ["m5", "m10", "f"]:
    A = A.with_columns((pl.col(f"{pre}x") * pl.col("sign")).alias(f"{pre}ax"), (pl.col(f"{pre}y") * pl.col("sign") * pl.col("side")).alias(f"{pre}ay"))
x0, y0, half_a = A["x_att"].to_numpy(), (A["y_att"] * A["side"]).to_numpy(), A["half"].to_numpy()
m5 = A.select("m5ax", "m5ay").to_numpy()
m10 = A.select("m10ax", "m10ay").to_numpy()
fut = A.select("fax", "fay").to_numpy()
F = arrival_design(x0, y0, (np.c_[x0, y0] - m5) / 0.5, (m5 - m10) / 0.5, half_a, A["crosser_x"].to_numpy(), A["crosser_y_abs"].to_numpy())
has_f, has_y = ~np.isnan(F).any(1), ~np.isnan(fut).any(1)
groups = A["match_id"].to_numpy()
disp = np.zeros((len(A), 2))
for g in np.unique(groups):  # fit on other matches' complete rows, predict this match's rows with features
    tr, te = (groups != g) & has_f & has_y, (groups == g) & has_f
    beta, *_ = np.linalg.lstsq(F[tr], fut[tr] - np.c_[x0, y0][tr], rcond=None)
    disp[te] = F[te] @ beta
arr = np.c_[x0, y0] + disp
log(f"arrival model: {has_f.sum()} of {len(A)} candidates have the features (others stay where they are)")

spot = np.empty(len(A))
for g in np.unique(groups):
    sh = shots.filter(pl.col("match_id") != g)
    w_geo = fit_logistic(sh.select("dist", "angle").to_numpy(), sh["goal"].to_numpy().astype(float), 1.0)
    te = groups == g
    px = np.minimum(arr[te, 0], half_a[te] - 0.5)
    spot[te] = predict_logistic(w_geo, np.c_[np.hypot(half_a[te] - px, arr[te, 1]), goal_angle(px, arr[te, 1], half_a[te])])
A = A.with_columns(pl.Series("spot_xg", spot), pl.Series("arr_x", arr[:, 0]), pl.Series("arr_y", arr[:, 1]))
A = A.join(XT, on=["match_id", "possession_id", "player_id"], how="left").with_columns(
    (pl.col("threat") * pl.col("spot_xg")).alias("danger"),
    (pl.col("threat") * pl.col("xthreat").fill_null(0.0)).alias("danger_xt"),
)
log(f"danger: spot xG at arrival median {np.median(spot):.3f} (p90 {np.quantile(spot, .9):.3f}); candidates with SkillCorner xThreat "
    f"{A['xthreat'].is_not_null().mean():.0%}; correlation of the two danger measures {np.corrcoef(A['danger'], A['danger_xt'])[0, 1]:.2f}")
top_d = A.sort("danger", descending=True).group_by(KEY, maintain_order=True).first().select(KEY + [pl.col("player_id").alias("top_danger_id")])
top_x = A.sort("danger_xt", descending=True).group_by(KEY, maintain_order=True).first().select(KEY + [pl.col("player_id").alias("top_xt_id")])
cmp = crosses.select(KEY + ["top_id"]).join(top_d, on=KEY).join(top_x, on=KEY)
log(f"top attacker by danger = top threat (PC4) in {(cmp['top_danger_id'] == cmp['top_id']).mean():.0%} of crosses; "
    f"by xThreat danger {(cmp['top_xt_id'] == cmp['top_id']).mean():.0%}; the two danger measures agree in {(cmp['top_danger_id'] == cmp['top_xt_id']).mean():.0%}")


# --- AO4-AO5: plans per cross ---------------------------------------------------------------------
def pct(shift: float) -> float:
    """Share of observed last-second deviations smaller than this shift (AO6)."""
    return float(np.searchsorted(DEV_SORTED, shift) / len(DEV_SORTED))


D = D.with_row_index("_r")
crosses_idx = crosses.select(KEY + ["t_d", "team_id", "top_id", "broken_4", "well_observed"])
a_groups = {k: g for k, g in A.group_by(KEY)}
d_groups = {k: g for k, g in D.group_by(KEY)}


def run(window: str, rho_key: str, danger_col: str) -> pl.DataFrame:
    w = WINDOWS[window]
    cal, rho = calib[window], calib[window][rho_key]
    out = []
    for cr in crosses_idx.iter_rows(named=True):
        k = (cr["match_id"], cr["possession_id"])
        a, d = a_groups[k], d_groups[k]
        half, sign = d["half"][0], d["sign"][0]
        goal = np.array([sign * half, 0.0])
        apos = a.select("x", "y").to_numpy()
        dz = d.filter(pl.col("p0x").is_not_null())
        dpos = dz.select("p0x", "p0y").to_numpy()
        # actual cover at t_d (PC5): goal-side and within R
        dist = np.linalg.norm(dpos[:, None, :] - apos[None, :, :], axis=2)
        gs = np.linalg.norm(dpos[:, None, :] - goal, axis=2) < np.linalg.norm(apos - goal, axis=1)[None, :]
        cover = gs & (dist <= RADIUS_M)
        r = dz["_r"].to_numpy()
        # fixed: nearest to the crosser at the decision time, within 5 m
        cx, cy = dz[f"c{w}_x"].to_numpy(), dz[f"c{w}_y"].to_numpy()
        pw = dz.select(f"w{w}_x", f"w{w}_y").to_numpy()
        dc = np.hypot(pw[:, 0] - cx, pw[:, 1] - cy)
        fixed = np.zeros(len(dz), bool)
        if np.isfinite(dc).any() and np.nanmin(dc) <= FIXED_M:
            fixed[np.nanargmin(dc)] = True
        mom = cal["mom"][r]
        movable = ~fixed & np.isfinite(mom).all(1) & (cal["dgoal"][r] <= MOVABLE_GOAL_M)
        other = cover[~movable].any(0) if (~movable).any() else np.zeros(len(a), bool)
        mi = np.flatnonzero(movable)
        shift = np.full((len(mi), len(a)), np.inf)
        spots = np.zeros((len(mi), len(a), 2))
        for jj in range(len(a)):
            if len(mi):
                dd, pts = lens_nearest(mom[mi], np.repeat(apos[jj][None], len(mi), 0), np.repeat(goal[None], len(mi), 0), RADIUS_M)
                shift[:, jj], spots[:, jj] = dd, pts
        dang = a[danger_col].to_numpy()
        res = best_plans(dang, other, cover[mi], shift, rho)
        top_j = int(np.flatnonzero(a["player_id"].to_numpy() == cr["top_id"])[0])
        assert bool(cover[:, top_j].any()) == (not cr["broken_4"]), "actual cover differs from PC5"
        row = dict(match_id=cr["match_id"], possession_id=cr["possession_id"], D=float(dang.sum()), U_actual=res["U_actual"],
                   U_single=res["U_single"], U_coord=res["U_coord"], U_indep=res["U_indep"], n_movable=len(mi), fixed=bool(fixed.any()),
                   n_indep_moves=len(res["moves_indep"]),
                   indep_collision=len({j for _, j, _ in res["moves_indep"]}) < len(res["moves_indep"]),
                   n_coord_moves=len(res["moves_coord"]), n_combos=res["n_combos"],
                   feasible_pairs=int((shift <= rho).sum()))
        if res["moves_single"]:
            i, j, s = res["moves_single"][0]
            row |= dict(def_id=int(dz["def_id"][int(mi[i])]), att_id=int(a["player_id"][j]), shift=s, shift_pct=pct(s),
                        def_x=float(dpos[mi[i], 0]), def_y=float(dpos[mi[i], 1]), spot_x=float(spots[i, j, 0]), spot_y=float(spots[i, j, 1]),
                        att_danger=float(dang[j]), att_is_top=bool(a["player_id"][j] == cr["top_id"]))
            k_ = int(mi[i])
            label = ("near miss" if (gs[:, j] & (dist[:, j] <= 5.0)).any() else "wrong side" if (dist[:, j] <= RADIUS_M).any()
                     else "free runner")
            instr = ("keep going" if s == 0 else "get goal-side" if dist[k_, j] <= RADIUS_M and not gs[k_, j]
                     else "tighten" if gs[k_, j] else "pick him up")
            row |= dict(label=label, instruction=instr, switch=bool(cover[k_].any()))
        row["coord_moves"] = "; ".join(f"{int(dz['def_id'][int(mi[i])])}->{int(a['player_id'][j])} ({s:.1f} m)" for i, j, s in res["moves_coord"])
        out.append(row)
    df = pl.DataFrame(out, infer_schema_length=None)  # rows without a move lack the move fields: fix the order
    return df.select([c for c in df.columns if c != "coord_moves"] + ["coord_moves"]).sort(KEY)


def summarise(res: pl.DataFrame, label: str) -> None:
    tot = res.select(pl.col("D", "U_actual", "U_single", "U_coord").sum()).row(0, named=True)
    single = res.filter(pl.col("U_single") < pl.col("U_actual") - 1e-12)
    coord_more = res.filter(pl.col("U_coord") < pl.col("U_single") - 1e-12)
    gain_all = tot["U_actual"] - tot["U_coord"]
    log(f"[{label}] {res.height} crosses; total danger {tot['D']:.1f}; left uncovered: actual {tot['U_actual']:.1f} "
        f"({tot['U_actual'] / tot['D']:.0%}), best single change {tot['U_single']:.1f} ({tot['U_single'] / tot['D']:.0%}), "
        f"best coordinated {tot['U_coord']:.1f} ({tot['U_coord'] / tot['D']:.0%})")
    log(f"  a single change lowers uncovered danger in {single.height} crosses ({single.height / res.height:.0%}); coordination adds "
        f"more in {coord_more.height} ({coord_more.height / res.height:.0%}); single change achieves "
        f"{(tot['U_actual'] - tot['U_single']) / gain_all:.0%} of the coordinated gain" if gain_all > 0 else "  no achievable gain")
    log(f"  independent best moves (AO9): uncovered {res['U_indep'].sum():.1f} ({res['U_indep'].sum() / tot['D']:.0%}); worse than the best "
        f"single change in {(res['U_indep'] > res['U_single'] + 1e-12).mean():.0%} of crosses, worse than as played in "
        f"{(res['U_indep'] > res['U_actual'] + 1e-12).mean():.0%}; two defenders chase the same attacker in {res['indep_collision'].mean():.0%}; "
        f"defenders moving: median {res.filter(pl.col('n_indep_moves') > 0)['n_indep_moves'].median()} when anyone moves")
    if single.height:
        log(f"  single moves: shift median {single['shift'].median():.2f} m; larger than {single['shift_pct'].median():.0%} of observed "
            f"last-second deviations (median); move covers the top threat in {single['att_is_top'].mean():.0%}")


log("\n== Main: 1.0 s window, reach = p95 deviation, danger = chance of being picked out x spot xG at arrival ==")
main = run("1.0 s", "rho95", "danger")
log(f"movable defenders per cross: median {main['n_movable'].median():.0f}; crosser marker fixed in {main['fixed'].mean():.0%}; "
    f"reachable (defender, attacker) pairs per cross: median {main['feasible_pairs'].median():.0f}, zero in "
    f"{(main['feasible_pairs'] == 0).mean():.0%}; max plans enumerated {main['n_combos'].max()}")
summarise(main, "main")
broken = crosses.select(KEY + ["broken_4"])
sub = main.join(broken, on=KEY)
for b in [True, False]:
    s = sub.filter(pl.col("broken_4") == b)
    log(f"  rule {'broken' if b else 'kept'} ({s.height}): single change lowers uncovered danger in "
        f"{(s['U_single'] < s['U_actual'] - 1e-12).mean():.0%}; uncovered share actual {s['U_actual'].sum() / s['D'].sum():.0%} -> single "
        f"{s['U_single'].sum() / s['D'].sum():.0%} -> coordinated {s['U_coord'].sum() / s['D'].sum():.0%}")

fixes = main.filter(pl.col("U_single") < pl.col("U_actual") - 1e-12).with_columns((pl.col("U_actual") - pl.col("U_single")).alias("gain"))
log("\n== AO10: what kind of fix, and what would the instruction be? (single changes, descriptive) ==")
for col in ["label", "instruction"]:
    log(fixes.group_by(col).agg(pl.len().alias("crosses"), (pl.col("gain").sum() / fixes["gain"].sum()).round(2).alias("share of gain"),
        pl.col("shift").median().round(2).alias("median course change m"), pl.col("switch").mean().round(2).alias("switch share"))
        .sort("crosses", descending=True))

log("\n== AO8 sensitivity (reported, decides nothing) ==")
summarise(run("1.0 s", "rho99", "danger"), "reach = p99 deviation")
summarise(run("1.5 s", "rho95", "danger"), "1.5 s window, p95")
summarise(run("1.0 s", "rho95", "danger_xt"), "danger = chance of being picked out x SkillCorner xThreat")
summarise(main.join(crosses.select(KEY + ["well_observed"]), on=KEY).filter(pl.col("well_observed")), "well-observed crosses only")

# --- Outcomes alongside (descriptive) -------------------------------------------------------------
res = main.join(crosses.select(KEY + ["xg", "shots", "goals", "any_shot", "well_observed", "t_d"]), on=KEY).with_columns(
    (pl.col("U_single") < pl.col("U_actual") - 1e-12).alias("fixable"))
fx, xg, gm = res["fixable"].to_numpy(), res["xg"].to_numpy(), res["match_id"].to_numpy()
bt = match_bootstrap(xg, gm, lambda i: xg[i][fx[i]].mean() - xg[i][~fx[i]].mean(), n=B, seed=SEED)
log("\n== What followed (descriptive, not evidence that the change would have helped) ==")
log(f"xG per cross when a single change would have lowered uncovered danger {xg[fx].mean():.3f} (n={fx.sum()}) vs not {xg[~fx].mean():.3f} "
    f"(n={(~fx).sum()}): difference {xg[fx].mean() - xg[~fx].mean():+.3f} [{np.quantile(bt, .025):+.3f}, {np.quantile(bt, .975):+.3f}]; "
    f"goals {int(res.filter(pl.col('fixable'))['goals'].sum())} vs {int(res.filter(~pl.col('fixable'))['goals'].sum())}")

# --- Review table: every cross where a single change would have covered more danger ---------------
nm = names
table = (
    res.filter(pl.col("fixable"))
    .join(clock, on=KEY, how="left")
    .join(nm.rename({"player_id": "def_id", "name": "move_defender"}), on=["match_id", "def_id"], how="left")
    .join(nm.rename({"player_id": "att_id", "name": "to_cover"}), on=["match_id", "att_id"], how="left")
    .sort(KEY)
    .select("match_id", pl.col("time_end").alias("clock"), pl.col("t_d").alias("frame"), "possession_id", "move_defender", "to_cover",
            pl.col("att_is_top").alias("to_cover_is_top_threat"), "label", "instruction", "switch", pl.col("shift").round(1).alias("shift_m"),
            pl.col("shift_pct").round(2).alias("shift_larger_than_share"), pl.col("D").round(4), pl.col("U_actual").round(4),
            pl.col("U_single").round(4), pl.col("U_coord").round(4), pl.col("U_indep").round(4), "coord_moves", "shots", pl.col("xg").round(3), "goals", "well_observed")
)
table.write_csv(OUT_TABLE)
main.write_parquet(IN / "assignment_crosses.parquet")
A.select(KEY + ["player_id", "threat", "spot_xg", "xthreat", "danger", "danger_xt", "arr_x", "arr_y"]).write_parquet(IN / "assignment_attackers.parquet")
OUT_TXT.write_text("\n".join(lines) + "\n", encoding="utf-8")
log(f"\nwritten: {OUT_TXT}, {OUT_TABLE} ({table.height} rows), {IN / 'assignment_crosses.parquet'}, {IN / 'assignment_attackers.parquet'}")
