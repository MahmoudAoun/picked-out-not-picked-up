"""Exploration (discovery matches only): who gets picked out by the cross, and who wins the ball?

Split and candidate features are logged in notes/decisions.md before this was run. Features use
only information up to the delivery frame t_d. Needs outputs of 03 and 04. Run from the repo root:
    PYTHONPATH=. python notebooks/05_who_is_picked_out.py
"""
import numpy as np
import polars as pl

from src.data.loading import FPS, PROCESSED_DIR, load_match_meta, load_players, load_tracking
from src.features.crosses import attack_sign_expr
from src.models.logistic import auc, log_loss_each, lomo_predict, match_bootstrap

DISCOVERY = [1874553, 1886347, 1899585, 1959846, 1996436, 2007448, 2007721, 2010085, 2011166, 2016236]
IN = PROCESSED_DIR / "crosses"
pl.Config.set_tbl_rows(40)

k1 = pl.read_parquet(IN / "k1_runs.parquet").filter(pl.col("match_id").is_in(DISCOVERY))
runs = pl.read_parquet(IN / "S_runs.parquet").select("match_id", "run_id", "runner_id", "carrier_id", "team_id", "period", "t_d", "xthreat")
duels = pl.read_parquet(IN / "duels.parquet")

feats = []
for mid in DISCOVERY:
    meta, players = load_match_meta(mid), load_players(mid)
    half = meta["pitch_length"] / 2
    r = runs.filter(pl.col("match_id") == mid).join(k1.select("run_id"), on="run_id", how="semi")
    pos = load_tracking(mid).select("frame", "player_id", "x", "y")
    r = r.with_columns(attack_sign_expr(meta).alias("sign"))

    def at(df, offset, who, pre):
        return (
            df.with_columns((pl.col("t_d") - offset).alias("_f"))
            .join(pos.rename({"frame": "_f", "player_id": who, "x": f"{pre}x", "y": f"{pre}y"}), on=["_f", who], how="left")
            .drop("_f")
        )

    r = at(at(at(r, 0, "runner_id", "r0"), 5, "runner_id", "r5"), 3, "runner_id", "r3")
    r = at(r, 0, "carrier_id", "c0")
    # Nearest goal-side defender at t_d, for the blind-side test.
    d0 = duels.filter((pl.col("match_id") == mid) & (pl.col("frame") == pl.col("t_d"))).select("run_id", "gs1_id", "gs1_d")
    d10 = duels.filter((pl.col("match_id") == mid) & (pl.col("frame") == pl.col("t_d") - FPS)).select("run_id", pl.col("gs1_d").alias("gs1_d_prev"))
    r = r.join(d0, on="run_id", how="left").join(d10, on="run_id", how="left")
    r = r.join(pos.rename({"frame": "t_d", "player_id": "gs1_id", "x": "dx", "y": "dy"}), on=["t_d", "gs1_id"], how="left")
    r = r.join(players.select(pl.col("player_id").alias("runner_id"), "position_group", "role"), on="runner_id", how="left")

    def dgoal(px, py):
        return ((half - pl.col(px) * pl.col("sign")) ** 2 + pl.col(py) ** 2).sqrt()

    # Blind side: angle at the defender between ball (crosser at t_d) and runner > 90 degrees.
    v1x, v1y = pl.col("c0x") - pl.col("dx"), pl.col("c0y") - pl.col("dy")
    v2x, v2y = pl.col("r0x") - pl.col("dx"), pl.col("r0y") - pl.col("dy")
    feats.append(r.with_columns(
        (((pl.col("r0x") - pl.col("r3x")) ** 2 + (pl.col("r0y") - pl.col("r3y")) ** 2).sqrt() / 0.3).alias("speed"),
        ((dgoal("r5x", "r5y") - dgoal("r0x", "r0y")) / 0.5).alias("closing_speed"),
        (((pl.col("r0y") - pl.col("r5y")) * pl.col("sign") * (pl.col("c0y") * pl.col("sign")).sign()) / 0.5).alias("lateral_to_near_post"),
        (pl.col("gs1_d").fill_null(10).clip(upper_bound=10) - pl.col("gs1_d_prev").fill_null(10).clip(upper_bound=10)).alias("sep_change_1s"),
        pl.when(pl.col("gs1_id").is_null()).then(None).otherwise((v1x * v2x + v1y * v2y) < 0).alias("blind_side"),
    ).select("match_id", "run_id", "position_group", "role", "speed", "closing_speed", "lateral_to_near_post",
             "sep_change_1s", "blind_side", "xthreat"))

df = k1.join(pl.concat(feats), on=["match_id", "run_id"]).with_columns(
    pl.len().over("match_id", "possession_id").alias("n_runners"),
    pl.col("received").cast(pl.Float64).alias("rec"),
)
print(f"discovery: {df.height} runners, {df.select("match_id", "possession_id").n_unique()} crosses, targeted {int(df['y'].sum())} ({df['y'].mean():.3f})")


def rate_table(col: str, bins: list | None = None, labels: list | None = None) -> None:
    d = df if bins is None else df.with_columns(pl.col(col).cut(bins, labels=labels).alias(col))
    t = d.group_by(col).agg(
        pl.len().alias("n"), pl.col("y").mean().round(3).alias("picked_out"),
        pl.col("rec").filter(pl.col("y") == 1).mean().round(3).alias("won_ball_if_picked"),
        pl.col("y").filter(pl.col("y") == 1).len().alias("n_picked"),
    ).sort(col)
    print(f"\n-- {col}"); print(t)


rate_table("n_runners")
rate_table("position_group")
rate_table("speed", [2, 4, 6], ["<2", "2-4", "4-6", "6+"])
rate_table("closing_speed", [0, 2, 4], ["away", "0-2", "2-4", "4+"])
rate_table("lateral_to_near_post", [-2, 0, 2], ["far post fast", "far post", "near post", "near post fast"])
rate_table("sep_change_1s", [-1, 0, 1], ["closing in", "slightly closing", "slightly gaining", "gaining"])
rate_table("blind_side")
rate_table("runner_x", [36, 41.5, 47], ["outside box", "box edge-spot", "spot-6yd", "6yd box"])
rate_table("runner_y_rel", [-9.16, 0, 9.16], ["far wide", "far post", "near post", "near wide"])
rate_table("xthreat", [0.03, 0.08, 0.2], ["<0.03", "0.03-0.08", "0.08-0.2", "0.2+"])

# Held-out comparison within discovery (exploratory): does the run add to location + number of runners?
print("\n== held-out (leave one discovery match out), outcome = picked out ==")
d = df.with_columns(
    pl.col("blind_side").cast(pl.Float64).fill_null(0.0),
    (pl.col("position_group") == "Center Forward").cast(pl.Float64).alias("is_cf"),
    pl.col("n_runners").cast(pl.Float64),
).drop_nulls(["speed", "closing_speed", "lateral_to_near_post"])
y, g = d["y"].to_numpy(), d["match_id"].to_numpy()
sets = {
    "location (K1 baseline)": ["runner_x", "runner_y_rel", "crosser_x", "crosser_y_abs"],
    "+ n_runners": ["runner_x", "runner_y_rel", "crosser_x", "crosser_y_abs", "n_runners"],
    "+ n_runners + role": ["runner_x", "runner_y_rel", "crosser_x", "crosser_y_abs", "n_runners", "is_cf"],
    "+ n_runners + role + run": ["runner_x", "runner_y_rel", "crosser_x", "crosser_y_abs", "n_runners", "is_cf",
                                 "speed", "closing_speed", "lateral_to_near_post", "sep_change_1s", "blind_side"],
    "SkillCorner xthreat only (reference)": ["xthreat"],
}
base = None
for name, cols in sets.items():
    p = lomo_predict(d.select(cols).to_numpy(), y, g, 1.0)
    ll = log_loss_each(y, p)
    if base is None:
        base = ll
    gain = base - ll
    ci = np.quantile(match_bootstrap(gain, g, lambda i: gain[i].mean(), n=1000), [0.025, 0.975])
    print(f"{name:42s} AUC {auc(y, p):.3f} | log-loss gain vs location {gain.mean():+.4f} [{ci[0]:+.4f}, {ci[1]:+.4f}]")
df.write_parquet(IN / "discovery_runs.parquet")
