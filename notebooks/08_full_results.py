"""Results after the confirmation run: held-out (10 matches) tables and pooled 20-match estimates.

Run after 07_confirmation.py (uses its confirmation_runs.parquet). Nothing here is a new test:
held-out tables describe the single confirmation run; pooled 20-match numbers mix discovery
(where the features were chosen, so likely inflated) with held-out matches and are labelled as such.
Run from the repo root:
    PYTHONPATH=. python notebooks/08_full_results.py
"""
import numpy as np
import polars as pl

from src.data.loading import PROCESSED_DIR
from src.models.logistic import auc, fit_logistic, log_loss_each, lomo_predict, match_bootstrap, predict_logistic

L2, B, SEED = 1.0, 2000, 0
LOCATION = ["runner_x", "runner_y_rel", "crosser_x", "crosser_y_abs"]
H1_BASE = LOCATION + ["n_runners"]
H1_FULL = H1_BASE + ["speed", "closing_speed"]
H2_FEATURES = LOCATION + ["sep"]

df = pl.read_parquet(PROCESSED_DIR / "crosses" / "confirmation_runs.parquet")
df = df.with_columns(
    pl.col("speed").cut([2, 4, 6], labels=["<2", "2-4", "4-6", "6+"]).alias("speed_band"),
    pl.col("closing_speed").cut([0, 2, 4], labels=["away", "0-2", "2-4", "4+"]).alias("closing_band"),
    pl.col("sep").cut([2, 3, 4, 6], labels=["<=2 tracked", "2-3 loose", "3-4", "4-6", "6+"]).alias("sep_band"),
)
splits = {"discovery (10)": df.filter(pl.col("split") == "discovery"),
          "held-out (10)": df.filter(pl.col("split") == "confirmation"),
          "all 20": df}


def table(col: str, outcome: str, only_picked: bool = False) -> None:
    rows = []
    for name, d in splits.items():
        d = d.filter(pl.col("y") == 1) if only_picked else d
        t = d.group_by(col).agg(pl.col(outcome).mean().alias("rate"), pl.len().alias("n")).sort(col)
        rows.append({str(r[col]): f"{r['rate']:.0%} (n={r['n']})" for r in t.iter_rows(named=True)} | {"split": name})
    cols = list(dict.fromkeys(k for r in rows for k in r if k != "split"))
    print(f"-- by {col}")
    print(pl.DataFrame([{c: r.get(c, "") for c in ["split", *cols]} for r in rows]))


pl.Config.set_tbl_width_chars(200)
pl.Config.set_tbl_hide_dataframe_shape(True)
pl.Config.set_tbl_hide_column_data_types(True)

print("== Stage 1: share of runners picked out (targeted), by the run at the moment of the cross ==")
table("speed_band", "y")
table("closing_band", "y")
table("n_runners", "y")

print("\n== Stage 2: share of picked-out runners who win the ball (received), by separation at the cross ==")
table("sep_band", "rec", only_picked=True)
table("blind_side", "rec", only_picked=True)

# H1 in numbers: held-out log loss of each model (same fits as 07).
tr, te = splits["discovery (10)"], splits["held-out (10)"]
y_te = te["y"].to_numpy()
p_b = predict_logistic(fit_logistic(tr.select(H1_BASE).to_numpy(), tr["y"].to_numpy(), L2), te.select(H1_BASE).to_numpy())
p_f = predict_logistic(fit_logistic(tr.select(H1_FULL).to_numpy(), tr["y"].to_numpy(), L2), te.select(H1_FULL).to_numpy())
ll_const = log_loss_each(y_te, np.full(len(y_te), tr["y"].mean())).mean()
ll_b, ll_f = log_loss_each(y_te, p_b).mean(), log_loss_each(y_te, p_f).mean()
print("\n== H1 on the held-out matches, in numbers ==")
print(f"log loss: constant rate {ll_const:.4f} | location + n_runners {ll_b:.4f} | + speed + closing speed {ll_f:.4f}")
print(f"improvement of the run model over baseline: {ll_b - ll_f:.4f} ({(ll_b - ll_f) / ll_b:.1%} of the baseline log loss)")
q = np.quantile(p_f, [1 / 3, 2 / 3])
for lab, m in [("lowest third", p_f <= q[0]), ("middle third", (p_f > q[0]) & (p_f <= q[1])), ("highest third", p_f > q[1])]:
    print(f"  runners in the {lab} of predicted chance: predicted {p_f[m].mean():.0%}, actually picked out {y_te[m].mean():.0%} (n={m.sum()})")

print("\n== Pooled over all 20 matches (labelled: includes discovery, where features were chosen) ==")
y, g = df["y"].to_numpy(), df["match_id"].to_numpy()
pb, pf = lomo_predict(df.select(H1_BASE).to_numpy(), y, g, L2), lomo_predict(df.select(H1_FULL).to_numpy(), y, g, L2)
gain = log_loss_each(y, pb) - log_loss_each(y, pf)
lo, hi = np.quantile(match_bootstrap(gain, g, lambda i: gain[i].mean(), n=B, seed=SEED), [0.025, 0.975])
print(f"stage 1, leave-one-match-out over 20: log-loss gain {gain.mean():+.4f} [{lo:+.4f}, {hi:+.4f}]; AUC {auc(y, pb):.3f} -> {auc(y, pf):.3f}")

pk = df.filter(pl.col("y") == 1)
X2, y2, g2 = pk.select(H2_FEATURES).to_numpy(), pk["rec"].to_numpy(), pk["match_id"].to_numpy()
w, _, sd = fit_logistic(X2, y2, L2)
b = match_bootstrap(y2, g2, lambda i: fit_logistic(X2[i], y2[i], L2)[0][-1], n=B, seed=SEED)
lo, hi = np.quantile(b, [0.025, 0.975])
print(f"stage 2, separation coefficient for received ({len(y2)} picked-out runners): {w[-1]:+.3f} per SD [{lo:+.3f}, {hi:+.3f}] "
      f"(per metre {w[-1] / sd[-1]:+.3f}, odds ratio per metre {np.exp(w[-1] / sd[-1]):.2f})")
sep = pk["sep"].to_numpy()
free, tracked = sep > 3.0, sep <= 2.0


def rate_diff(idx: np.ndarray) -> float:
    f, t = idx[free[idx]], idx[tracked[idx]]
    return y2[f].mean() - y2[t].mean() if len(f) and len(t) else np.nan


lo, hi = np.nanquantile(match_bootstrap(y2, g2, rate_diff, n=B, seed=SEED), [0.025, 0.975])
print(f"stage 2, received free (> 3 m) {y2[free].mean():.0%} (n={free.sum()}) vs tracked (<= 2 m) {y2[tracked].mean():.0%} "
      f"(n={tracked.sum()}): {y2[free].mean() - y2[tracked].mean():+.3f} [{lo:+.3f}, {hi:+.3f}]")
