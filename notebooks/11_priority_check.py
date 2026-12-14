"""Priority check (PC1-PC12, pre-registered 2026-12-14 in notes/crosses_definitions.md). EXPLORATORY: all 20 matches.

Rule being checked: at the moment of the cross, the attacker most likely to be picked out should have a
goal-side outfield defender within R = 4 m. Steps: candidates in or near the box (PC2), held-out threat
score (PC3), top threat (PC4), covered / broken (PC5-PC6), why (PC7), what followed (PC8), kept vs
broken (PC9), sensitivity (PC10), team view (PC11), review table and a sanity frame (PC12).
Outcome comparisons are associations (R comes from exploratory separation bands), not effects.

`--no-outcomes` stops after the threat model and coverage (no shots, xG or goals are read).
Needs the outputs of 03 (S_situations, S_runs, shots_xg). Run from the repo root:
    PYTHONPATH=. python notebooks/11_priority_check.py
"""
import sys

import matplotlib.pyplot as plt
import numpy as np
import polars as pl
from mplsoccer import Pitch

from src.data.loading import FPS, PROCESSED_DIR, load_events, load_match_meta, load_players, load_tracking
from src.features.crosses import delivery_positions, run_features
from src.features.priority import RADIUS_M, box_candidates, candidate_coverage, candidate_defender_pairs, diagnose, is_covered
from src.models.logistic import auc, lomo_predict, match_bootstrap

L2, B, SEED = 1.0, 2000, 0
RADII = [3.0, 4.0, 5.0]
SHOT_WINDOW_S = 10
FEATURES = ["runner_x", "runner_y_rel", "crosser_x", "crosser_y_abs", "n_cand", "speed", "closing_speed"]
LABEL_ON_ASSIST = {(1925299, "8_790")}  # goal label sits on the pass before the shot (notebooks/06_goal_counts.py)

IN = PROCESSED_DIR / "crosses"
OUT_TXT = PROCESSED_DIR / "priority_check_output.txt"
OUT_TABLE = PROCESSED_DIR / "priority_broken_crosses.csv"
NO_OUTCOMES = "--no-outcomes" in sys.argv

lines: list[str] = []


def log(*parts: object) -> None:
    line = " ".join(str(p) for p in parts)
    print(line)
    lines.append(line)


def ci(boots: np.ndarray, signed: bool = True) -> str:
    lo, hi = np.nanquantile(boots, [0.025, 0.975])
    return f"[{lo:+.3f}, {hi:+.3f}]" if signed else f"[{lo:.3f}, {hi:.3f}]"


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return float("nan"), float("nan")
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return c - h, c + h


# --- PC1: delivered open-play crosses ---------------------------------------------------------
sits = pl.read_parquet(IN / "S_situations.parquet").filter((pl.col("phase") != "set_play") & (pl.col("end_type") == "pass"))
assert sits.height == 482, sits.height
s_runs = pl.read_parquet(IN / "S_runs.parquet")
xg = pl.read_parquet(IN / "shots_xg.parquet").select("match_id", pl.col("event_id").alias("shot_id"), "xg_heldout")

cands, pairs, shots, names, teams, clock = [], [], [], [], [], []
for mid in sorted(sits["match_id"].unique().to_list()):
    meta, players, ev, trk = load_match_meta(mid), load_players(mid), load_events(mid), load_tracking(mid)
    sm = sits.filter(pl.col("match_id") == mid)

    # PC2: candidates from tracking; `targeted` from passing_option events and cross_receiver runs.
    c = box_candidates(sm, trk, players, meta)
    po = ev.filter((pl.col("event_type") == "passing_option") & pl.col("associated_player_possession_event_id").is_in(sm["possession_id"].implode()))
    lab = pl.concat([
        po.select(pl.col("associated_player_possession_event_id").alias("possession_id"), "player_id", "targeted", pl.lit(False).alias("run_tag")),
        s_runs.filter(pl.col("match_id") == mid).select("possession_id", pl.col("runner_id").alias("player_id"), "targeted", pl.lit(True).alias("run_tag")),
    ]).group_by("possession_id", "player_id").agg(pl.col("targeted").fill_null(False).any(), pl.col("run_tag").any())
    c = c.join(lab, on=["possession_id", "player_id"], how="left").with_columns(
        pl.col("targeted").fill_null(False), pl.col("run_tag").fill_null(False),
        pl.concat_str("possession_id", pl.lit(":"), pl.col("player_id").cast(pl.String)).alias("run_id"),
        pl.col("player_id").alias("runner_id"),
    )
    gs1 = pl.DataFrame(schema={"run_id": pl.String, "gs1_id": pl.Int64})
    c = (c.join(delivery_positions(c, trk, meta), on="run_id", how="left")
         .join(run_features(c, trk, gs1, meta).select("run_id", "speed", "closing_speed"), on="run_id", how="left"))
    p = candidate_defender_pairs(c, trk, players, meta)
    c = c.join(candidate_coverage(p), on=["possession_id", "player_id"], how="left")
    cands.append(c.with_columns(pl.lit(mid).alias("match_id")))
    pairs.append(p.with_columns(pl.lit(mid).alias("match_id")))
    # every listed target of the cross, in the box or not (to check whether the target is a candidate)
    teams.append(sm.select("possession_id", pl.lit(mid).alias("match_id"),
                           pl.when(pl.col("team_id") == meta["home_team"]["id"]).then(pl.lit(meta["away_team"]["short_name"]))
                           .otherwise(pl.lit(meta["home_team"]["short_name"])).alias("defending_team"),
                           pl.when(pl.col("team_id") == meta["home_team"]["id"]).then(pl.lit(meta["home_team"]["short_name"]))
                           .otherwise(pl.lit(meta["away_team"]["short_name"])).alias("crossing_team"))
                 .join(lab.filter(pl.col("targeted")).group_by("possession_id").agg(pl.len().alias("n_targets_listed")), on="possession_id", how="left"))
    names.append(pl.DataFrame([{"match_id": mid, "player_id": q["id"], "name": q["short_name"]} for q in meta["players"]]))
    pp = ev.filter(pl.col("event_type") == "player_possession")
    clock.append(pp.select(pl.lit(mid).alias("match_id"), pl.col("event_id").alias("possession_id"), "time_end"))
    if not NO_OUTCOMES:
        shots.append(pp.filter(pl.col("end_type") == "shot").select(
            pl.lit(mid).alias("match_id"), pl.col("event_id").alias("shot_id"), pl.col("player_id").alias("shooter_id"),
            pl.col("team_id").alias("shot_team"), pl.col("period").alias("shot_period"), pl.col("frame_end").alias("shot_frame"),
            pl.col("game_interruption_after").alias("after")))

cands = pl.concat(cands, how="diagonal_relaxed")
pairs = pl.concat(pairs, how="diagonal_relaxed")
teams, names, clock = pl.concat(teams), pl.concat(names), pl.concat(clock)
KEY = ["match_id", "possession_id"]

pl.Config.set_tbl_hide_dataframe_shape(True)
pl.Config.set_tbl_hide_column_data_types(True)
pl.Config.set_tbl_width_chars(250)
pl.Config.set_tbl_cols(20)
pl.Config.set_tbl_rows(40)

# --- Samples and data checks -----------------------------------------------------------------
cands = cands.with_columns(
    pl.len().over(KEY).cast(pl.Float64).alias("n_cand"),
    pl.any_horizontal(pl.col(FEATURES[:4] + ["speed", "closing_speed"]).is_null()).alias("missing"),
)
per_cross = cands.group_by(KEY).agg(pl.len().alias("n"), pl.col("missing").any(), pl.col("targeted").sum().alias("n_targeted"))
checked = per_cross.filter(~pl.col("missing")).select(KEY)
log("# Priority check (PC1-PC12), EXPLORATORY: all 20 matches")
log("\n== Samples (PC1-PC2) ==")
log(f"delivered open-play crosses {sits.height}; with >= 1 candidate in or within 2 m of the box {per_cross.height}; "
    f"no candidate {sits.height - per_cross.height}")
log(f"candidates {cands.height} ({int(cands['run_tag'].sum())} tagged cross runners); per cross mean {per_cross['n'].mean():.2f}, "
    f"median {per_cross['n'].median():.0f}, max {per_cross['n'].max()}")
log(f"candidates with a missing feature {int(cands['missing'].sum())} in {int(per_cross['missing'].sum())} crosses "
    f"-> checked crosses (all candidates scored) {checked.height}")
log("targeted candidates per checked cross:",
    per_cross.join(checked, on=KEY, how="semi")["n_targeted"].value_counts().sort("n_targeted").rows())
nt = teams.join(per_cross.select(KEY), on=KEY, how="anti")["n_targets_listed"].fill_null(0)
log(f"crosses without candidates: listed targets {nt.value_counts().sort('n_targets_listed').rows()}")

# --- PC3: threat score, leave one match out --------------------------------------------------
m = cands.join(checked, on=KEY, how="semi").sort(KEY + ["player_id"])
X, y, g = m.select(FEATURES).to_numpy(), m["targeted"].to_numpy().astype(float), m["match_id"].to_numpy()
p_lomo = lomo_predict(X, y, g, L2)
m = m.with_columns(pl.Series("threat", p_lomo))
log("\n== PC3: threat model (held out by match) ==")
log(f"{len(y)} candidates in {checked.height} crosses, {int(y.sum())} picked out ({y.mean():.1%})")
log(f"held-out AUC {auc(y, p_lomo):.3f}; speed alone {auc(y, m['speed'].to_numpy()):.3f}; "
    f"tagged runners only {auc(y[m['run_tag'].to_numpy()], p_lomo[m['run_tag'].to_numpy()]):.3f} "
    f"(H1 held-out AUC on tagged runners: 0.70); untagged only {auc(y[~m['run_tag'].to_numpy()], p_lomo[~m['run_tag'].to_numpy()]):.3f}")
b_auc = match_bootstrap(y, g, lambda i: auc(y[i], p_lomo[i]), n=B, seed=SEED)
log(f"AUC 95% match-bootstrap CI [{np.quantile(b_auc, .025):.3f}, {np.quantile(b_auc, .975):.3f}]")

m = m.with_columns(
    (pl.col("threat") == pl.col("threat").max().over(KEY)).alias("is_top"),
    (pl.col("speed") == pl.col("speed").max().over(KEY)).alias("is_fastest"),
)
one = m.filter(pl.col("targeted").sum().over(KEY) == 1)
hit = one.filter(pl.col("is_top")).group_by(KEY).agg(pl.col("targeted").first(), pl.col("n_cand").first(), pl.col("match_id").first().alias("mid"))
hit_fast = one.filter(pl.col("is_fastest")).group_by(KEY).agg(pl.col("targeted").first())
h, chance, gh = hit["targeted"].to_numpy().astype(float), 1 / hit["n_cand"].to_numpy(), hit["mid"].to_numpy()
log(f"crosses with exactly one picked-out candidate {hit.height}: top threat is the target {h.mean():.1%} "
    f"vs chance (mean 1/n) {chance.mean():.1%}; difference {h.mean() - chance.mean():+.3f} "
    f"{ci(match_bootstrap(h, gh, lambda i: h[i].mean() - chance[i].mean(), n=B, seed=SEED))}; "
    f"fastest candidate is the target {hit_fast['targeted'].mean():.1%}")

# --- PC4-PC6: top threat, covered, rule broken -----------------------------------------------
top = m.filter(pl.col("is_top")).group_by(KEY).first()  # ties: first by player_id
fast = m.filter(pl.col("is_fastest")).group_by(KEY).first()
assert top.height == checked.height
cross = top.select(
    KEY + ["t_d", "period", "team_id", "carrier_id", pl.col("player_id").alias("top_id"), "threat", "speed", "targeted",
           "gs_d", "near_id", "near_d", "is_detected", "near3_det", "n_cand", "run_tag"]
).with_columns(
    *[(~is_covered(pl.col("gs_d"), r)).alias(f"broken_{r:.0f}") for r in RADII],
    (pl.col("is_detected") & pl.col("near3_det")).alias("well_observed"),
).join(fast.select(KEY + [(~is_covered(pl.col("gs_d"), RADIUS_M)).alias("broken_fastest")]), on=KEY)
diag = diagnose(top.select("match_id", "possession_id", "player_id", "near_id", "near_d").with_columns(
    pl.concat_str("match_id", pl.lit("|"), "possession_id").alias("possession_id")),
    pairs.with_columns(pl.concat_str("match_id", pl.lit("|"), "possession_id").alias("possession_id")), RADIUS_M)
cross = cross.with_columns(pl.concat_str("match_id", pl.lit("|"), "possession_id").alias("_k")).join(
    diag.rename({"possession_id": "_k"}), on="_k").drop("_k")
cross = cross.with_columns(pl.when(pl.col("broken_4")).then(pl.col("diagnosis")).otherwise(pl.lit("rule kept")).alias("diagnosis"))

log("\n== PC4-PC6: is the top threat covered (goal-side outfield defender within R at the cross)? ==")
gc = cross["match_id"].to_numpy()
for r in RADII:
    br = cross[f"broken_{r:.0f}"].to_numpy().astype(float)
    log(f"R = {r:.0f} m: rule broken in {int(br.sum())} of {len(br)} crosses ({br.mean():.1%}) "
        f"{ci(match_bootstrap(br, gc, lambda i: br[i].mean(), n=B, seed=SEED), signed=False)}")
log(f"top threat: tagged cross runner {cross['run_tag'].mean():.0%}; median speed {cross['speed'].median():.1f} m/s; "
    f"nearest goal-side defender median {cross['gs_d'].median():.1f} m (none goal-side: {cross['gs_d'].null_count()})")
log(f"well-observed crosses (top threat and his 3 nearest defenders detected at t_d): {int(cross['well_observed'].sum())} of {cross.height}")

log("\n== PC7: why, when the rule is broken (R = 4 m) ==")
log(cross.group_by("diagnosis").agg(pl.len().alias("crosses"), pl.col("near_d").median().round(1).alias("median nearest defender (m)"))
    .with_columns((pl.col("crosses") / cross.height).round(3).alias("share of checked crosses")).sort("crosses", descending=True))
bk = cross.filter(pl.col("broken_4"))
log(f"descriptive, not pre-registered: in {int((bk['near_d'] <= RADIUS_M).sum())} of {bk.height} broken crosses a defender is within "
    f"{RADIUS_M:.0f} m of the top threat but not goal-side of him; {bk['gs_d'].null_count()} have no goal-side outfield defender at all")

# --- Sanity frame (first broken cross in the table, not chosen by outcome) -------------------
ex = cross.filter(pl.col("broken_4")).sort(KEY).row(0, named=True)
mid, pid = ex["match_id"], ex["possession_id"]
meta, players, trk = load_match_meta(mid), load_players(mid), load_tracking(mid)
fr = trk.filter(pl.col("frame") == ex["t_d"]).join(players, on="player_id")
cm = m.filter((pl.col("match_id") == mid) & (pl.col("possession_id") == pid))
pitch = Pitch(pitch_type="skillcorner", pitch_length=meta["pitch_length"], pitch_width=meta["pitch_width"], line_zorder=1)
fig, ax = pitch.draw(figsize=(10, 7))
att, dfn = fr.filter(pl.col("team_id") == ex["team_id"]), fr.filter(pl.col("team_id") != ex["team_id"])
ax.scatter(dfn["x"], dfn["y"], c="tab:red", s=60, zorder=3, label="defenders")
ax.scatter(att["x"], att["y"], c="lightgrey", edgecolors="k", s=60, zorder=3, label="attackers")
sc = ax.scatter(cm["x"], cm["y"], c=cm["threat"], cmap="viridis", vmin=0, vmax=max(0.5, cm["threat"].max()), s=120, edgecolors="k", zorder=4)
tt = cm.filter(pl.col("player_id") == ex["top_id"])
ax.add_patch(plt.Circle((tt["x"][0], tt["y"][0]), RADIUS_M, fill=False, ls="--", color="k", zorder=5))
cr = fr.filter(pl.col("player_id") == ex["carrier_id"])
ax.scatter(cr["x"], cr["y"], marker="*", s=250, c="gold", edgecolors="k", zorder=5, label="crosser")
fig.colorbar(sc, ax=ax, shrink=0.6, label="threat score (held-out P(picked out))")
ax.legend(loc="lower left")
ax.set_title(f"Sanity frame: match {mid}, possession {pid}, frame {ex['t_d']}: rule broken, {ex['diagnosis']}")
fig.savefig("figures/pc_sanity_frame.png", dpi=120, bbox_inches="tight")
log(f"\nsanity frame: figures/pc_sanity_frame.png (match {mid}, possession {pid}, frame {ex['t_d']})")

if NO_OUTCOMES:
    sys.exit(0)

# --- PC8: what followed (crossing team, within 10 s, same period) ----------------------------
shots = pl.concat(shots).with_columns(
    (pl.col("after").is_in(["goal_for", "goal_against"]).fill_null(False)
     | pl.struct("match_id", "shot_id").map_elements(lambda r: (r["match_id"], r["shot_id"]) in LABEL_ON_ASSIST, return_dtype=pl.Boolean)
     ).alias("goal")
).join(xg, on=["match_id", "shot_id"], how="left")
link = (
    cross.select(KEY + ["t_d", "period", "team_id", "top_id"]).join(shots, on="match_id")
    .filter((pl.col("shot_team") == pl.col("team_id")) & (pl.col("shot_period") == pl.col("period"))
            & pl.col("shot_frame").is_between(pl.col("t_d"), pl.col("t_d") + SHOT_WINDOW_S * FPS))
)
out = link.sort("shot_frame").group_by(KEY).agg(
    pl.len().alias("shots"), pl.col("xg_heldout").fill_null(0.0).sum().alias("xg"), pl.col("xg_heldout").is_null().sum().alias("shots_no_xg"),
    pl.col("goal").sum().alias("goals"), (pl.col("shooter_id").first() == pl.col("top_id").first()).alias("first_shot_by_top"),
)
cross = cross.join(out, on=KEY, how="left").with_columns(
    pl.col("shots").fill_null(0), pl.col("xg").fill_null(0.0), pl.col("goals").fill_null(0), pl.col("shots_no_xg").fill_null(0),
    pl.col("first_shot_by_top").fill_null(False), (pl.col("shots").fill_null(0) > 0).alias("any_shot"),
)
all_link = (sits.join(shots, on="match_id").filter((pl.col("shot_team") == pl.col("team_id")) & (pl.col("shot_period") == pl.col("period"))
            & pl.col("shot_frame").is_between(pl.col("t_d"), pl.col("t_d") + SHOT_WINDOW_S * FPS)))
log("\n== PC8: what followed (crossing team, within 10 s of the cross) ==")
log(f"all 482 crosses: distinct shots {all_link.select('match_id', 'shot_id').n_unique()}, distinct goals "
    f"{all_link.filter(pl.col('goal')).select('match_id', 'shot_id').n_unique()}; checked crosses: "
    f"{int(cross['any_shot'].sum())} with a shot, xG {cross['xg'].sum():.1f}, goals {int(cross['goals'].sum())}; "
    f"shots without xG (no tracking at the shot) {int(cross['shots_no_xg'].sum())}")


def compare(d: pl.DataFrame, flag: str, label: str) -> None:
    """PC9: kept vs broken, mean xG per cross and shot share with match-bootstrap CIs; goals as counts."""
    br, xgv, sh, gg = d[flag].to_numpy(), d["xg"].to_numpy(), d["any_shot"].to_numpy().astype(float), d["match_id"].to_numpy()

    def diff(v):
        return lambda i: v[i][br[i]].mean() - v[i][~br[i]].mean() if br[i].any() and (~br[i]).any() else np.nan

    k, b = d.filter(~pl.col(flag)), d.filter(pl.col(flag))
    log(f"[{label}] kept {k.height} / broken {b.height} crosses ({b.height / d.height:.0%} broken)")
    log(f"  xG per cross: kept {k['xg'].mean():.3f}, broken {b['xg'].mean():.3f}; difference {b['xg'].mean() - k['xg'].mean():+.3f} "
        f"{ci(match_bootstrap(xgv, gg, diff(xgv), n=B, seed=SEED))}")
    log(f"  share with a shot: kept {k['any_shot'].mean():.1%}, broken {b['any_shot'].mean():.1%}; difference "
        f"{b['any_shot'].mean() - k['any_shot'].mean():+.3f} {ci(match_bootstrap(sh, gg, diff(sh), n=B, seed=SEED))}")
    log(f"  goals: kept {int(k['goals'].sum())} ({k['goals'].sum() / k.height:.3f} per cross), broken {int(b['goals'].sum())} "
        f"({b['goals'].sum() / b.height:.3f} per cross); total xG kept {k['xg'].sum():.1f}, broken {b['xg'].sum():.1f}")


log("\n== PC9: rule kept vs broken (R = 4 m), main comparison ==")
compare(cross, "broken_4", "R = 4 m")
log(f"first shot taken by the top threat: kept {cross.filter(~pl.col('broken_4') & pl.col('any_shot'))['first_shot_by_top'].mean():.0%}, "
    f"broken {cross.filter(pl.col('broken_4') & pl.col('any_shot'))['first_shot_by_top'].mean():.0%} (of crosses with a shot)")
log("-- by diagnosis (no CI, small groups)")
log(cross.group_by("diagnosis").agg(
    pl.len().alias("crosses"), pl.col("xg").mean().round(3).alias("xG per cross"), pl.col("any_shot").mean().round(2).alias("shot share"),
    pl.col("goals").sum().alias("goals"), pl.col("xg").sum().round(1).alias("total xG")).sort("crosses", descending=True))

log("\n== PC10: sensitivity (reported, decides nothing) ==")
compare(cross, "broken_3", "R = 3 m")
compare(cross, "broken_5", "R = 5 m")
compare(cross, "broken_fastest", "top threat = fastest candidate, R = 4 m")
compare(cross.filter(pl.col("well_observed")), "broken_4", "well-observed crosses only, R = 4 m")

log("\n== PC11: team view (descriptive, no ranking; defending team) ==")
tv = cross.join(teams.select(KEY + ["defending_team"]), on=KEY).group_by("defending_team").agg(
    pl.len().alias("crosses faced"), pl.col("broken_4").sum().alias("broken"),
    pl.col("xg").filter(pl.col("broken_4")).mean().round(3).alias("xG/cross broken"),
    pl.col("xg").filter(~pl.col("broken_4")).mean().round(3).alias("xG/cross kept"),
).sort("defending_team")
tv = tv.with_columns(
    (pl.col("broken") / pl.col("crosses faced")).round(2).alias("share broken"),
    pl.struct("broken", "crosses faced").map_elements(
        lambda s: "[{:.2f}, {:.2f}]".format(*wilson(s["broken"], s["crosses faced"])), return_dtype=pl.String).alias("95% CI (Wilson)"),
)
log(tv.select("defending_team", "crosses faced", "broken", "share broken", "95% CI (Wilson)", "xG/cross broken", "xG/cross kept"))

# --- PC12: review table of every cross where the rule was broken -----------------------------
nm = names.rename({"player_id": "top_id", "name": "top_threat"})
table = (
    cross.filter(pl.col("broken_4"))
    .join(teams.select(KEY + ["crossing_team", "defending_team"]), on=KEY)
    .join(clock, on=KEY, how="left")
    .join(nm, on=["match_id", "top_id"], how="left")
    .join(names.rename({"player_id": "near_id", "name": "nearest_defender"}), on=["match_id", "near_id"], how="left")
    .sort(KEY)
    .select("match_id", "period", pl.col("time_end").alias("clock"), pl.col("t_d").alias("frame"), "possession_id", "crossing_team",
            "defending_team", "top_threat", pl.col("threat").round(2), pl.col("speed").round(1).alias("speed_ms"),
            pl.col("targeted").alias("top_threat_picked_out"), pl.col("gs_d").round(1).alias("nearest_goal_side_m"),
            "nearest_defender", pl.col("near_d").round(1).alias("nearest_defender_m"), "diagnosis", "shots", pl.col("xg").round(3), "goals",
            "well_observed")
)
table.write_csv(OUT_TABLE)
cross.write_parquet(IN / "priority_crosses.parquet")
m.write_parquet(IN / "priority_candidates.parquet")
OUT_TXT.write_text("\n".join(lines) + "\n", encoding="utf-8")
log(f"\nwritten: {OUT_TXT}, {OUT_TABLE} ({table.height} rows), {IN / 'priority_crosses.parquet'}, {IN / 'priority_candidates.parquet'}")
