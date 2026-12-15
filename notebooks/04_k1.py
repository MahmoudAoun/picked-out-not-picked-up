"""K1: does a runner being free at the moment of the cross predict him being picked out?

Pre-registered in notes/crosses_definitions.md (K1 and its implementation details).
Needs the outputs of 03_gates_crosses.py. Run from the repo root:
    PYTHONPATH=. python notebooks/04_k1.py
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import polars as pl

from src.data.loading import PROCESSED_DIR, load_match_meta, load_tracking
from src.features.crosses import delivery_positions
from src.models.logistic import auc, log_loss_each, lomo_predict, match_bootstrap

IN = PROCESSED_DIR / "crosses"
L2, CAP, B = 1.0, 10.0, 2000
LOCATION = ["runner_x", "runner_y_rel", "crosser_x", "crosser_y_abs"]

runs = pl.read_parquet(IN / "S_runs.parquet").filter((pl.col("end_type") == "pass") & (pl.col("phase") != "set_play"))
duels = pl.read_parquet(IN / "duels.parquet")
at_d = duels.filter(pl.col("frame") == pl.col("t_d")).select("match_id", "run_id", "gs1_d", "closest_opp_d")
observed = duels.group_by("match_id", "run_id").agg(((pl.col("runner_det") & pl.col("near3_det")).mean() >= 0.8).alias("well_observed"))

pos = pl.concat([
    delivery_positions(runs.filter(pl.col("match_id") == mid), load_tracking(mid), load_match_meta(mid)).with_columns(match_id=pl.lit(mid))
    for mid in runs["match_id"].unique().sort().to_list()
])
df = (
    runs.select("match_id", "run_id", "possession_id", "targeted", "received", "lead_to_shot")
    .join(pos, on=["match_id", "run_id"])
    .join(at_d, on=["match_id", "run_id"])
    .join(observed, on=["match_id", "run_id"])
    .with_columns(
        pl.col("gs1_d").fill_null(CAP).clip(upper_bound=CAP).alias("sep"),
        pl.col("closest_opp_d").clip(upper_bound=CAP).alias("sep_any"),
        pl.col("targeted").cast(pl.Float64).alias("y"),
    )
    .drop_nulls(LOCATION + ["sep", "y"])
)
df.write_parquet(IN / "k1_runs.parquet")
print(f"runners {df.height} in {df.select("match_id", "possession_id").n_unique()} crosses, {df['match_id'].n_unique()} matches; targeted {int(df['y'].sum())} ({df['y'].mean():.3f})")
print("separation at delivery (m): quantiles", [round(df["sep"].quantile(q), 2) for q in (.1, .25, .5, .75, .9)],
      "| free (>3 m):", round((df["sep"] > 3).mean(), 3), "| tracked (<=2 m):", round((df["sep"] <= 2).mean(), 3))


def k1(d: pl.DataFrame, sep_col: str = "sep", free_at: float = 3.0, label: str = "primary") -> dict:
    y, g = d["y"].to_numpy(), d["match_id"].to_numpy()
    Xb = d.select(LOCATION).to_numpy()
    Xf = d.select(LOCATION + [sep_col]).to_numpy()
    pb, pf = lomo_predict(Xb, y, g, L2), lomo_predict(Xf, y, g, L2)
    gain = log_loss_each(y, pb) - log_loss_each(y, pf)
    boots = match_bootstrap(gain, g, lambda idx: gain[idx].mean(), n=B)
    sep = d[sep_col].to_numpy()
    free, tracked = sep > free_at, sep <= 2.0

    def rate_diff(idx):
        f, t = idx[free[idx]], idx[tracked[idx]]
        return y[f].mean() - y[t].mean() if len(f) and len(t) else np.nan

    diff_boot = match_bootstrap(y, g, rate_diff, n=B)
    out = dict(
        label=label, n=len(y),
        gain=gain.mean(), gain_lo=np.quantile(boots, 0.025), gain_hi=np.quantile(boots, 0.975),
        auc_base=auc(y, pb), auc_full=auc(y, pf),
        rate_free=y[free].mean(), n_free=int(free.sum()), rate_tracked=y[tracked].mean(), n_tracked=int(tracked.sum()),
        diff=y[free].mean() - y[tracked].mean(), diff_lo=np.nanquantile(diff_boot, 0.025), diff_hi=np.nanquantile(diff_boot, 0.975),
    )
    out["pass"] = out["gain_lo"] > 0 and out["diff_lo"] > 0
    return out


def show(r: dict) -> None:
    print(f"[{r['label']}] n={r['n']}")
    print(f"  (a) held-out log-loss gain from separation: {r['gain']:.4f} [95% CI {r['gain_lo']:.4f}, {r['gain_hi']:.4f}]; AUC {r['auc_base']:.3f} -> {r['auc_full']:.3f}")
    print(f"  (b) targeted rate free {r['rate_free']:.3f} (n={r['n_free']}) vs tracked {r['rate_tracked']:.3f} (n={r['n_tracked']}): "
          f"diff {r['diff']:+.3f} [95% CI {r['diff_lo']:+.3f}, {r['diff_hi']:+.3f}]")
    print(f"  K1 {'PASS' if r['pass'] else 'FAIL'}")


print("\n== K1 (gating) ==")
main = k1(df)
show(main)

print("\n== Sensitivity (reported, not gating) ==")
show(k1(df.filter(pl.col("well_observed")), label="well-observed runs only"))
show(k1(df, free_at=4.0, label="free boundary 4 m"))
show(k1(df.drop_nulls("sep_any"), sep_col="sep_any", label="closest-opponent separation (SkillCorner-compatible)"))

print("\n== Secondary: within-cross choice ==")
multi = df.group_by("match_id", "possession_id").agg(
    pl.len().alias("n"), pl.col("y").sum().alias("n_targeted"),
    (pl.col("sep").arg_max() == pl.col("y").arg_max()).alias("freest_targeted"),
).filter((pl.col("n") >= 2) & (pl.col("n_targeted") == 1))
print(f"crosses with >= 2 runners and exactly one targeted: {multi.height}")
print(f"freest runner was the target: {multi['freest_targeted'].mean():.3f} vs chance {(1 / multi['n']).mean():.3f}")

# Sanity / candidate figure: targeted rate by separation band.
bands = [0, 1, 2, 3, 4, 6, CAP + 0.01]
labels = ["0-1", "1-2", "2-3", "3-4", "4-6", "6+"]
t = df.with_columns(pl.col("sep").cut(bands[1:-1], labels=labels).alias("band")).group_by("band").agg(
    pl.col("y").mean().alias("rate"), pl.len().alias("n")).sort("band")
print("\ntargeted rate by separation band:")
print(t)
fig, ax = plt.subplots(figsize=(6, 3.5))
se = np.sqrt(t["rate"] * (1 - t["rate"]) / t["n"])
ax.errorbar(range(len(t)), t["rate"], yerr=1.96 * se, fmt="o-", capsize=3)
ax.set_xticks(range(len(t)), [f"{b}\n(n={n})" for b, n in zip(t["band"], t["n"])])
ax.set_xlabel("distance to nearest goal-side defender at the cross (m)")
ax.set_ylabel("share of runners picked out")
ax.set_title("K1 sanity check: are free runners targeted more?")
Path("figures").mkdir(exist_ok=True)
fig.savefig("figures/k1_targeted_by_separation.png", dpi=120, bbox_inches="tight")
print("plot: figures/k1_targeted_by_separation.png")
