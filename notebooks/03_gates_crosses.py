"""Gates G1-G6 for the defending-crosses project (pre-registered in notes/crosses_definitions.md).

Run from the repo root:
    PYTHONPATH=. python notebooks/03_gates_crosses.py
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import polars as pl
from mplsoccer import Pitch

from src.data.loading import (
    FPS, PROCESSED_DIR, load_ball, load_events, load_match_meta, load_phases, load_players, load_tracking, match_ids,
)
from src.features.crosses import (
    add_speed, detect_crosses, detect_releases, detect_runners, duel_frames, duel_summary,
    skillcorner_cross_runs, skillcorner_crosses,
)
from src.models.xg import FULL, GEOMETRY, auc, calibration_check, leave_one_match_out, log_loss, shot_table

TOL = FPS  # +-1.0 s when matching tracking-only crosses to SkillCorner situations
OUT = PROCESSED_DIR / "crosses"
OUT.mkdir(parents=True, exist_ok=True)
pl.Config.set_tbl_rows(30)
pl.Config.set_tbl_cols(12)

s_runs, s_sits, t_crosses, t_runners, g1_rows, unmatched_s, duels, sep_checks = [], [], [], [], [], [], [], []
for mid in match_ids():
    meta, players, ev = load_match_meta(mid), load_players(mid), load_events(mid)
    tracking, ball, phases = load_tracking(mid), load_ball(mid), load_phases(mid)

    runs = skillcorner_cross_runs(ev)
    sits = skillcorner_crosses(runs)
    primary = sits.filter((pl.col("end_type") == "pass") & (pl.col("phase") != "set_play"))
    tc = detect_crosses(ball, tracking, players, meta, phases).with_columns(match_id=pl.lit(mid))
    tr = detect_runners(tc, add_speed(tracking), players, meta).with_columns(match_id=pl.lit(mid))

    # G1: match each primary S situation to the nearest T cross by the same team within TOL.
    m = (
        primary.select("match_id", "possession_id", "team_id", pl.col("t_d").alias("t_s_d"), "runner_ids")
        .join(tc.select("team_id", pl.col("t_d").alias("t_t_d")), on="team_id")
        .filter((pl.col("t_t_d") - pl.col("t_s_d")).abs() <= TOL)
        .sort((pl.col("t_t_d") - pl.col("t_s_d")).abs())
        .unique("possession_id", keep="first")
    )
    g1_rows.append(m)
    # Diagnostic for misses: was any release (any origin) by the same team detected near t_d?
    rel = detect_releases(ball, tracking).join(players.select("player_id", "team_id"), left_on="carrier_id", right_on="player_id")
    miss = primary.join(m.select("possession_id"), on="possession_id", how="anti")
    miss = miss.with_columns(
        pl.Series("any_release_near", [
            bool(rel.filter((pl.col("team_id") == r["team_id"]) & ((pl.col("frame") - r["t_d"]).abs() <= TOL)).height)
            for r in miss.iter_rows(named=True)
        ], dtype=pl.Boolean),
    )
    unmatched_s.append(miss.select("match_id", "possession_id", "t_d", "any_release_near"))

    # Duels for runs in primary situations: window [min(t_s, t_d - 1 s), t_d].
    pr = runs.join(primary.select("possession_id"), on="possession_id", how="semi").with_columns(
        lo=pl.min_horizontal("t_s", pl.col("t_d") - FPS), hi=pl.col("t_d")
    )
    ds = duel_summary(duel_frames(pr, tracking, players, meta)).with_columns(match_id=pl.lit(mid))
    duels.append(ds.join(pr.select("run_id", "t_d"), on="run_id"))
    # G6: closest opponent at each run's own end frame vs SkillCorner separation_end.
    at_end = duel_summary(duel_frames(runs.with_columns(lo=pl.col("run_end"), hi=pl.col("run_end")), tracking, players, meta))
    sep_checks.append(at_end.join(runs.select("run_id", "separation_end"), on="run_id").with_columns(match_id=pl.lit(mid)))

    s_runs.append(runs.with_columns(match_id=pl.lit(mid)))
    s_sits.append(sits)
    t_crosses.append(tc)
    t_runners.append(tr)
    print(f"{mid}: S situations {sits.height} (primary {primary.height}), T crosses {tc.height}, matched {m.height}")

S_runs, S_sits = pl.concat(s_runs, how="diagonal_relaxed"), pl.concat(s_sits, how="diagonal_relaxed")
T, TR, M = pl.concat(t_crosses), pl.concat(t_runners), pl.concat(g1_rows)
D, SEP, MISS = pl.concat(duels), pl.concat(sep_checks), pl.concat(unmatched_s)
for name, df in [("S_runs", S_runs), ("S_situations", S_sits), ("T_crosses", T), ("T_runners", TR), ("G1_matches", M), ("duels", D)]:
    df.write_parquet(OUT / f"{name}.parquet")

primary_n = S_sits.filter((pl.col("end_type") == "pass") & (pl.col("phase") != "set_play")).height
print("\n== G1 tracking-only crosses vs SkillCorner ==")
recall = M.height / primary_n
matched_t = M.select("match_id", "t_t_d").unique().height
precision = matched_t / T.height
print(f"primary S situations {primary_n}, T crosses {T.height}, matched {M.height}")
print(f"recall {recall:.3f} (pass >= 0.80) | precision {precision:.3f} (pass >= 0.70) -> {'PASS' if recall >= 0.8 and precision >= 0.7 else 'FAIL'}")
print("unmatched S with any release by the same team within 1 s:", MISS["any_release_near"].sum(), "of", MISS.height)

print("\n== G2 tracking-only runners vs cross_receiver runs (matched situations) ==")
s_set = M.select("match_id", "t_t_d", "runner_ids").explode("runner_ids", empty_as_null=True).rename({"runner_ids": "runner_id"}).drop_nulls()
t_set = TR.join(M.select("match_id", pl.col("t_t_d").alias("t_d")).unique(), on=["match_id", "t_d"], how="semi").rename({"t_d": "t_t_d"}).select("match_id", "t_t_d", "runner_id")
both = s_set.join(t_set, on=["match_id", "t_t_d", "runner_id"], how="inner").height
r2, p2 = both / s_set.height, both / max(t_set.height, 1)
print(f"S runners {s_set.height}, T runners {t_set.height}, both {both}")
print(f"recall {r2:.3f} (pass >= 0.75) | precision {p2:.3f} (pass >= 0.60) -> {'PASS' if r2 >= 0.75 and p2 >= 0.6 else 'FAIL'}")

print("\n== G3 observation in the run window (runner + 3 nearest outfield defenders detected) ==")
obs = D.group_by("run_id", "match_id").agg((pl.col("runner_det") & pl.col("near3_det")).mean().alias("share"))
g3 = (obs["share"] >= 0.8).mean()
print(f"runs {obs.height}; share of runs observed in >= 80% of frames: {g3:.3f} (pass >= 0.70) -> {'PASS' if g3 >= 0.7 else 'FAIL'}")
print("per-frame share fully observed (median over runs):", round(obs["share"].median(), 3))

print("\n== G5 pairing ambiguity at delivery ==")
at_d = D.filter(pl.col("frame") == pl.col("t_d"))
has2 = at_d.filter(pl.col("gs1_d").is_not_null() & pl.col("gs2_d").is_not_null())
amb = ((has2["gs2_d"] - has2["gs1_d"]) <= 1.0).mean()
close = has2.filter(pl.col("gs1_d") <= 3.0)
amb_close = ((close["gs2_d"] - close["gs1_d"]) <= 1.0).mean()
print(f"runs at t_d {at_d.height}; with two goal-side defenders {has2.height}; ambiguous {amb:.3f} (pass <= 0.40) -> {'PASS' if amb <= 0.4 else 'FAIL'}")
print(f"ambiguous among runs whose nearest goal-side defender is within 3 m: {amb_close:.3f} (n={close.height})")
print("no goal-side outfield defender at all at t_d:", at_d["gs1_d"].null_count())

print("\n== G6 our closest-opponent distance vs SkillCorner separation_end (run end frame) ==")
diff = (SEP["closest_opp_d"] - SEP["separation_end"]).abs().drop_nulls()
print(f"runs compared {diff.len()}; median |diff| {diff.median():.3f} m (pass <= 0.3); p90 {diff.quantile(0.9):.3f} -> {'PASS' if diff.median() <= 0.3 else 'FAIL'}")

print("\n== G4 xG model (held out by match) ==")
shots = pl.concat([shot_table(mid) for mid in match_ids()])
shots.write_parquet(OUT / "shots.parquet")
y = shots["goal"].to_numpy().astype(float)
print(f"shots {shots.height}, goals {int(y.sum())}, headers {int(shots['header'].sum())}, set-piece shots {int(shots['set_piece'].sum())}")
p_const = leave_one_match_out(shots, None, 0.0)
res = {"constant": (log_loss(y, p_const), np.nan, p_const)}
for name, feats in [("geometry", GEOMETRY), ("full", FULL)]:
    best = None
    for l2 in [0.0001, 0.01, 0.1, 1.0, 10.0]:
        p = leave_one_match_out(shots, feats, l2)
        ll = log_loss(y, p)
        print(f"  {name:8s} l2={l2:<7} log loss {ll:.4f}  AUC {auc(y, p):.3f}")
        if best is None or ll < best[0]:
            best = (ll, l2, p)
    res[name] = best
for name, (ll, l2, p) in res.items():
    tot, goals, (lo, hi), ok = calibration_check(y, p)
    print(f"{name:8s} best l2 {l2}: log loss {ll:.4f}, AUC {auc(y, p) if name != 'constant' else float('nan'):.3f}, total xG {tot:.1f} vs {goals} goals, 95% interval [{lo}, {hi}] {'ok' if ok else 'OUT'}")
full_ok = res["full"][0] < res["constant"][0] and res["full"][0] < res["geometry"][0] and calibration_check(y, res["full"][2])[3]
geo_ok = res["geometry"][0] < res["constant"][0] and calibration_check(y, res["geometry"][2])[3]
print("G4:", "PASS (full model)" if full_ok else ("FALLBACK (geometry-only passes)" if geo_ok else "FAIL (use xthreat)"))
chosen = "full" if full_ok else "geometry"
shots.with_columns(xg_heldout=pl.Series(res[chosen][2])).write_parquet(OUT / "shots_xg.parquet")

# Sanity plot: one matched cross, broadcast coordinates.
ex = M.sort("match_id", "possession_id").row(0, named=True)
mid, t_d = ex["match_id"], ex["t_t_d"]
trk = load_tracking(mid).join(load_players(mid), on="player_id")
team = ex["team_id"]
ballp = load_ball(mid).filter(pl.col("frame").is_between(t_d - 20, t_d + 20))
pitch = Pitch(pitch_type="skillcorner", pitch_length=105, pitch_width=68, line_zorder=1)
fig, ax = pitch.draw(figsize=(9, 6))
now = trk.filter(pl.col("frame") == t_d)
for is_att, colour in [(True, "tab:red"), (False, "tab:blue")]:
    s = now.filter((pl.col("team_id") == team) == is_att)
    ax.scatter(s["x"], s["y"], c=colour, s=60, zorder=3, label="attacking team" if is_att else "defending team")
ax.plot(ballp["x"], ballp["y"], "k.-", ms=3, lw=1, label="ball, t_d - 2 s to t_d + 2 s", zorder=2)
for rid in ex["runner_ids"]:
    path = trk.filter((pl.col("player_id") == rid) & pl.col("frame").is_between(t_d - 30, t_d))
    ax.plot(path["x"], path["y"], "r-", lw=2, zorder=2)
tr_ids = TR.filter((pl.col("match_id") == mid) & (pl.col("t_d") == t_d))["runner_id"].to_list()
rr = now.filter(pl.col("player_id").is_in(tr_ids))
ax.scatter(rr["x"], rr["y"], facecolors="none", edgecolors="black", s=250, zorder=4, label="tracking-only runners")
ax.legend(loc="upper left", fontsize=7, bbox_to_anchor=(0, -0.02), ncol=2)
ax.set_title(f"Match {mid}, cross at frame {t_d}; red lines = SkillCorner cross runs (last 3 s)")
Path("figures").mkdir(exist_ok=True)
fig.savefig("figures/gate_cross_example.png", dpi=120, bbox_inches="tight")
print("\nSanity plot: figures/gate_cross_example.png")
