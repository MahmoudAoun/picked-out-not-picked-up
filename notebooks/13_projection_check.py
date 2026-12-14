"""Exploratory (2026-12-14): how well can we predict where each attacker will be when the ball arrives?

For every priority-check candidate (notebook 11), predict his position 1.2 s after the cross (median flight
time to the reception) from tracking up to the cross only, and compare with where he actually was:
- static: he stays where he is;
- constant velocity: he keeps his velocity over the last 0.3 s (or 0.5 s);
- fitted: a linear model of the displacement (velocity now and 0.5 s earlier, position, distance to goal,
  crosser position), fitted leave-one-match-out.
Then: does the choice change the danger ranking (P(picked out) x geometry xG at the predicted spot)?
No outcome (shots, goals) is used. Needs 03 (shots_xg) and 11 (priority_candidates). Run from the repo root:
    PYTHONPATH=. python notebooks/13_projection_check.py
"""
import numpy as np
import polars as pl

from src.data.loading import PROCESSED_DIR, load_match_meta, load_tracking
from src.features.crosses import attack_sign_expr
from src.models.logistic import fit_logistic, predict_logistic
from src.models.xg import goal_angle

IN = PROCESSED_DIR / "crosses"
AHEAD = 12  # frames = 1.2 s

m = pl.read_parquet(IN / "priority_candidates.parquet")
shots = pl.read_parquet(IN / "shots_xg.parquet")
geo = fit_logistic(shots.select("dist", "angle").to_numpy(), shots["goal"].to_numpy().astype(float), 1.0)

rows = []
for mid in m["match_id"].unique().sort().to_list():
    meta, trk = load_match_meta(mid), load_tracking(mid)
    c = m.filter(pl.col("match_id") == mid).with_columns(attack_sign_expr(meta).alias("sign"), pl.lit(meta["pitch_length"] / 2).alias("half"))
    for off, tag in [(-3, "m3"), (-5, "m5"), (-10, "m10"), (AHEAD, "f")]:
        pos = trk.select((pl.col("frame") - off).alias("t_d"), "player_id", pl.col("x").alias(f"x_{tag}"), pl.col("y").alias(f"y_{tag}"),
                         pl.col("is_detected").alias(f"det_{tag}"))
        c = c.join(pos, on=["t_d", "player_id"], how="left")
    rows.append(c)
d = pl.concat(rows, how="diagonal_relaxed")
# Attacking frame, y flipped so that + is the crosser's side (as in the threat model).
side = (pl.col("runner_y_rel") / pl.col("y_att")).sign().fill_nan(1.0).fill_null(1.0)
d = d.with_columns(side.alias("side")).with_columns(
    *[(pl.col(f"x_{t}") * pl.col("sign")).alias(f"ax_{t}") for t in ["m3", "m5", "m10", "f"]],
    *[(pl.col(f"y_{t}") * pl.col("sign") * pl.col("side")).alias(f"ay_{t}") for t in ["m3", "m5", "m10", "f"]],
    (pl.col("y_att") * pl.col("side")).alias("ay_0"),
).drop_nulls(["ax_m3", "ax_m5", "ax_m10", "ax_f"])
x0, y0 = d["x_att"].to_numpy(), d["ay_0"].to_numpy()
fx, fy = d["ax_f"].to_numpy(), d["ay_f"].to_numpy()
t = AHEAD / 10
v3 = np.c_[(x0 - d["ax_m3"].to_numpy()) / 0.3, (y0 - d["ay_m3"].to_numpy()) / 0.3]
v5 = np.c_[(x0 - d["ax_m5"].to_numpy()) / 0.5, (y0 - d["ay_m5"].to_numpy()) / 0.5]
v10 = np.c_[(d["ax_m5"].to_numpy() - d["ax_m10"].to_numpy()) / 0.5, (d["ay_m5"].to_numpy() - d["ay_m10"].to_numpy()) / 0.5]
half = d["half"].to_numpy()
F = np.c_[np.ones(len(d)), v5, v10, x0 - half, y0, np.hypot(half - x0, y0), d["crosser_x"].to_numpy() - half, d["crosser_y_abs"].to_numpy()]
Y = np.c_[fx - x0, fy - y0]
g = d["match_id"].to_numpy()
fit = np.empty_like(Y)
for mid in np.unique(g):
    te = g == mid
    beta, *_ = np.linalg.lstsq(F[~te], Y[~te], rcond=None)
    fit[te] = F[te] @ beta

pred = {
    "static": np.c_[x0, y0],
    "constant velocity (0.3 s)": np.c_[x0, y0] + v3 * t,
    "constant velocity (0.5 s)": np.c_[x0, y0] + v5 * t,
    "fitted model (held out by match)": np.c_[x0, y0] + fit,
}
det = d["det_f"].to_numpy().astype(bool)
speed = d["speed"].to_numpy()


def spot_xg(p: np.ndarray) -> np.ndarray:
    px = np.minimum(p[:, 0], half - 0.5)
    return predict_logistic(geo, np.c_[np.hypot(half - px, p[:, 1]), goal_angle(px, p[:, 1], half)])


actual = np.c_[fx, fy]
thr = d["threat"].to_numpy()
key = (d["match_id"].cast(pl.String) + "|" + d["possession_id"]).to_numpy()
danger_actual = thr * spot_xg(actual)


def top_of(score: np.ndarray) -> dict:
    df = pl.DataFrame({"k": key, "s": score, "i": np.arange(len(key))})
    return dict(df.sort("s", descending=True).group_by("k", maintain_order=True).first().select("k", "i").iter_rows())


top_actual = top_of(danger_actual)
top_threat = top_of(thr)
print(f"{len(d)} candidates with tracking at -1.0 s and +1.2 s ({det.mean():.0%} detected at +1.2 s); errors on detected rows")
print(f"{'method':36s} {'median err':>10s} {'p90 err':>8s} {'median err, 6+ m/s':>19s} {'same top danger as actual spot':>31s}")
for name, p in pred.items():
    err = np.hypot(p[:, 0] - fx, p[:, 1] - fy)
    top_p = top_of(thr * spot_xg(p))
    agree = np.mean([top_p[k] == top_actual[k] for k in top_actual])
    print(f"{name:36s} {np.median(err[det]):10.2f} {np.quantile(err[det], .9):8.2f} {np.median(err[det & (speed >= 6)]):19.2f} {agree:31.0%}")
print(f"top danger (any method) vs top threat (P(picked out) only): same attacker in "
      f"{np.mean([top_of(thr * spot_xg(pred['constant velocity (0.5 s)']))[k] == top_threat[k] for k in top_threat]):.0%} of crosses (constant velocity 0.5 s)")
