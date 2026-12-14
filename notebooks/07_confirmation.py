"""Confirmation of H1-H3 on the 10 held-out matches. RUN ONCE.

Pre-registered in notes/crosses_definitions.md ("Confirmation after K1"); the split is in
notes/decisions.md and re-derived below from its seed.
- H1: models fitted on the discovery matches only, scored on the confirmation matches.
- H2, H3: fitted and tested on the confirmation matches only.
- 95% CIs by bootstrapping confirmation matches (2,000 resamples, seed 0).
Features come from `src.features.crosses.run_features`, which is checked below to reproduce the
discovery features of notebook 05 exactly before any confirmation outcome is used.

The script refuses to run if its output file already exists. Rerunning (`--rerun`) is only for a
bug that does not depend on the results, and must be logged in decisions.md with the reason.
Needs the outputs of 03 and 05 (05 needs 04). Run from the repo root:
    PYTHONPATH=. python notebooks/07_confirmation.py
"""
import datetime as dt
import hashlib
import sys
from pathlib import Path

import numpy as np
import polars as pl

from src.data.loading import PROCESSED_DIR, load_match_meta, load_tracking, match_ids
from src.features.crosses import run_features
from src.models.logistic import auc, fit_logistic, log_loss_each, match_bootstrap, predict_logistic

DISCOVERY = [1874553, 1886347, 1899585, 1959846, 1996436, 2007448, 2007721, 2010085, 2011166, 2016236]
CONFIRMATION = [1925299, 1927964, 1953632, 1986691, 1996435, 2006229, 2006363, 2013725, 2015213, 2017461]
L2, B, SEED = 1.0, 2000, 0
LOCATION = ["runner_x", "runner_y_rel", "crosser_x", "crosser_y_abs"]
H1_BASE = LOCATION + ["n_runners"]
H1_FULL = H1_BASE + ["speed", "closing_speed"]
H2_FEATURES = LOCATION + ["sep"]

IN = PROCESSED_DIR / "crosses"
OUT_TXT = PROCESSED_DIR / "confirmation_output.txt"
OUT_RUNS = IN / "confirmation_runs.parquet"

if OUT_TXT.exists() and "--rerun" not in sys.argv:
    sys.exit(f"{OUT_TXT} exists: the confirmation has already been run. See the docstring before using --rerun.")

lines: list[str] = []


def log(*parts: object) -> None:
    line = " ".join(str(p) for p in parts)
    print(line)
    lines.append(line)


def ci(boots: np.ndarray) -> tuple[float, float]:
    lo, hi = np.nanquantile(boots, [0.025, 0.975])
    return float(lo), float(hi)


log(f"# Confirmation run {dt.datetime.now().isoformat(timespec='seconds')}")
log(f"# script sha256 {hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:16]}")

# --- 1. Split: must be the seeded permutation recorded before discovery ------------------------
perm = np.random.default_rng(2026).permutation(sorted(match_ids()))
assert sorted(perm[:10].tolist()) == DISCOVERY and sorted(perm[10:].tolist()) == CONFIRMATION, "split differs from decisions.md"

# --- 2. Features for all 20 matches, checked against discovery -------------------------------
k1 = pl.read_parquet(IN / "k1_runs.parquet").filter(pl.col("match_id").is_in(DISCOVERY + CONFIRMATION))
runs = pl.read_parquet(IN / "S_runs.parquet")
duels = pl.read_parquet(IN / "duels.parquet")
feats = []
for mid in DISCOVERY + CONFIRMATION:
    r = runs.filter(pl.col("match_id") == mid).join(k1.filter(pl.col("match_id") == mid).select("run_id"), on="run_id", how="semi")
    gs1 = duels.filter((pl.col("match_id") == mid) & (pl.col("frame") == pl.col("t_d"))).select("run_id", "gs1_id")
    feats.append(run_features(r, load_tracking(mid), gs1, load_match_meta(mid)).with_columns(match_id=pl.lit(mid)))
feats = pl.concat(feats)

disc_05 = pl.read_parquet(IN / "discovery_runs.parquet").select("match_id", "run_id", "speed", "closing_speed", "blind_side")
chk = disc_05.join(feats, on=["match_id", "run_id"], how="left", suffix="_new")
assert chk.height == disc_05.height
assert chk.select(
    pl.col("speed").eq_missing(pl.col("speed_new")).all()
    & pl.col("closing_speed").eq_missing(pl.col("closing_speed_new")).all()
    & pl.col("blind_side").eq_missing(pl.col("blind_side_new")).all()
).item(), "run_features does not reproduce notebook 05 on the discovery matches"
log("feature check: run_features reproduces notebook 05 on all", disc_05.height, "discovery runners")

df = (
    k1.join(feats, on=["match_id", "run_id"], how="left")
    .with_columns(
        pl.len().over("match_id", "possession_id").cast(pl.Float64).alias("n_runners"),
        pl.col("received").cast(pl.Float64).alias("rec"),
        pl.when(pl.col("match_id").is_in(DISCOVERY)).then(pl.lit("discovery"))
        .when(pl.col("match_id").is_in(CONFIRMATION)).then(pl.lit("confirmation")).alias("split"),
    )
)
assert df.height == k1.height
disc, conf = df.filter(pl.col("split") == "discovery"), df.filter(pl.col("split") == "confirmation")

log("\n== Samples ==")
for name, d in [("discovery", disc), ("confirmation", conf)]:
    log(f"{name}: {d.height} runners in {d.select('match_id', 'possession_id').n_unique()} crosses, "
        f"{d['match_id'].n_unique()} matches; missing speed {d['speed'].null_count()}, closing speed "
        f"{d['closing_speed'].null_count()}, blind side {d['blind_side'].null_count()} (no goal-side defender)")
    log(f"  features: median speed {d['speed'].median():.2f} m/s, closing {d['closing_speed'].median():.2f} m/s, "
        f"separation {d['sep'].median():.2f} m, runners per cross {d['n_runners'].mean():.2f}")

# --- 3. H1: the run decides who is picked out ------------------------------------------------
log("\n== H1 (gating): speed + closing speed add to location + number of runners, for `targeted` ==")
tr = disc.drop_nulls(["speed", "closing_speed"])
te = conf.drop_nulls(["speed", "closing_speed"])
y_tr, y_te, g_te = tr["y"].to_numpy(), te["y"].to_numpy(), te["match_id"].to_numpy()
m_base = fit_logistic(tr.select(H1_BASE).to_numpy(), y_tr, L2)
m_full = fit_logistic(tr.select(H1_FULL).to_numpy(), y_tr, L2)
p_base = predict_logistic(m_base, te.select(H1_BASE).to_numpy())
p_full = predict_logistic(m_full, te.select(H1_FULL).to_numpy())
gain = log_loss_each(y_te, p_base) - log_loss_each(y_te, p_full)
g_lo, g_hi = ci(match_bootstrap(gain, g_te, lambda i: gain[i].mean(), n=B, seed=SEED))
h1_pass = gain.mean() > 0 and g_lo > 0
log(f"trained on {len(y_tr)} discovery runners, scored on {len(y_te)} confirmation runners "
    f"({conf.height - te.height} dropped for missing features); targeted rate {y_te.mean():.3f}")
log(f"log-loss gain {gain.mean():+.4f} [95% CI {g_lo:+.4f}, {g_hi:+.4f}]; AUC {auc(y_te, p_base):.3f} -> {auc(y_te, p_full):.3f}")
log("full-model coefficients (per SD, fitted on discovery):",
    ", ".join(f"{c} {w:+.2f}" for c, w in zip(H1_FULL, m_full[0][1:])))
log(f"H1 {'PASS' if h1_pass else 'FAIL'}")

# --- 4. H2: space decides who wins the ball --------------------------------------------------
log("\n== H2 (gating): location-adjusted separation coefficient for `received`, picked-out runners ==")
h2 = conf.filter(pl.col("y") == 1)
X2, y2, g2 = h2.select(H2_FEATURES).to_numpy(), h2["rec"].to_numpy(), h2["match_id"].to_numpy()
w2, _, sd2 = fit_logistic(X2, y2, L2)
coef_sd, coef_m = w2[-1], w2[-1] / sd2[-1]
b_sd = match_bootstrap(y2, g2, lambda i: fit_logistic(X2[i], y2[i], L2)[0][-1], n=B, seed=SEED)
b_m = match_bootstrap(y2, g2, lambda i: (lambda m: m[0][-1] / m[2][-1])(fit_logistic(X2[i], y2[i], L2)), n=B, seed=SEED)
c_lo, c_hi = ci(b_sd)
m_lo, m_hi = ci(b_m)
h2_pass = coef_sd > 0 and c_lo > 0
log(f"{len(y2)} picked-out runners in {len(np.unique(g2))} matches; received rate {y2.mean():.3f}")
log(f"separation coefficient {coef_sd:+.3f} per SD [95% CI {c_lo:+.3f}, {c_hi:+.3f}] "
    f"(SD {sd2[-1]:.2f} m; per metre {coef_m:+.3f} [{m_lo:+.3f}, {m_hi:+.3f}], odds ratio per metre {np.exp(coef_m):.2f})")
log("discovery, same model (exploratory, for comparison): +0.641 per SD [0.37, 1.07] with 1,000 resamples; 167 runners")
log(f"H2 {'PASS' if h2_pass else 'FAIL'}")

sep2 = h2["sep"].to_numpy()
free, tracked = sep2 > 3.0, sep2 <= 2.0


def rate_diff(idx: np.ndarray, a: np.ndarray, b: np.ndarray, y: np.ndarray) -> float:
    ia, ib = idx[a[idx]], idx[b[idx]]
    return y[ia].mean() - y[ib].mean() if len(ia) and len(ib) else np.nan


ft_lo, ft_hi = ci(match_bootstrap(y2, g2, lambda i: rate_diff(i, free, tracked, y2), n=B, seed=SEED))
log(f"reported, not gating: received free (> 3 m) {y2[free].mean():.3f} (n={free.sum()}) vs tracked (<= 2 m) "
    f"{y2[tracked].mean():.3f} (n={tracked.sum()}): diff {y2[free].mean() - y2[tracked].mean():+.3f} [95% CI {ft_lo:+.3f}, {ft_hi:+.3f}]")
bands = h2.with_columns(pl.col("sep").cut([1, 2, 3, 4, 6], labels=["0-1", "1-2", "2-3", "3-4", "4-6", "6+"]).alias("band"))
log("received rate by separation band:",
    "; ".join(f"{r['band']} m {r['rate']:.2f} (n={r['n']})" for r in
              bands.group_by("band").agg(pl.col("rec").mean().alias("rate"), pl.len().alias("n")).sort("band").iter_rows(named=True)))

# --- 5. H3: blind side (secondary, decides nothing) ------------------------------------------
log("\n== H3 (secondary, not gating): received rate on the defender's blind side minus in view ==")
h3 = h2.drop_nulls("blind_side")
y3, g3, blind = h3["rec"].to_numpy(), h3["match_id"].to_numpy(), h3["blind_side"].to_numpy().astype(bool)
b_lo, b_hi = ci(match_bootstrap(y3, g3, lambda i: rate_diff(i, blind, ~blind, y3), n=B, seed=SEED))
log(f"blind side {y3[blind].mean():.3f} (n={blind.sum()}) vs in view {y3[~blind].mean():.3f} (n={(~blind).sum()}): "
    f"diff {y3[blind].mean() - y3[~blind].mean():+.3f} [95% CI {b_lo:+.3f}, {b_hi:+.3f}]; "
    f"{h2.height - h3.height} runners without a goal-side defender excluded")

# --- 6. Verdict per the pre-registered rules -------------------------------------------------
log("\n== Verdict ==")
log(f"H1 {'PASS' if h1_pass else 'FAIL'}, H2 {'PASS' if h2_pass else 'FAIL'}")
if h1_pass and h2_pass:
    log("Both confirmed. Next (pre-registered): re-estimate effect sizes on all 20 matches, labelled as such.")
elif h2_pass:
    log("H1 not confirmed: stage 1 (who is picked out) is reported as exploratory (project_plan.md, risks). H2 confirmed.")
else:
    log("H2 not confirmed: the defensive lever is not supported; both stages are reported as exploratory (crosses_definitions.md).")

df.write_parquet(OUT_RUNS)
OUT_TXT.write_text("\n".join(lines) + "\n", encoding="utf-8")
log(f"\nwritten: {OUT_TXT}, {OUT_RUNS}")
