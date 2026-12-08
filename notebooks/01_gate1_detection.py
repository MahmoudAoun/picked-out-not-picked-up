"""Gate 1 (exploration): how often is the losing team's back line actually observed at a possession loss?

Definitions are pre-registered in notes/decisions.md. Run from the repo root:
    PYTHONPATH=. python notebooks/01_gate1_detection.py
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import polars as pl
from mplsoccer import Pitch

from src.data.loading import PROCESSED_DIR, load_camera, load_events, load_players, load_tracking, match_ids
from src.features.detection import CORNERS, add_staleness, in_camera_view, possession_losses, team_depth_at

K = 4
OFFSETS = [0.0, 1.0, 2.0]
FIG_DIR = Path("figures")

rows, checks = [], []
for mid in match_ids():
    tracking = add_staleness(load_tracking(mid))
    players = load_players(mid)
    losses = possession_losses(load_events(mid))

    # Sanity: carrier's tracking position at the loss vs the event's (normalised) end location.
    carrier = losses.join(
        tracking.select("frame", "player_id", "x", "y", "is_detected"),
        left_on=["frame", "carrier_id"],
        right_on=["frame", "player_id"],
    ).with_columns(
        sign=pl.when(pl.col("attacking_side") == "left_to_right").then(1.0).otherwise(-1.0)
    )
    checks.append(
        carrier.select(
            "is_detected",
            dist=((pl.col("x") * pl.col("sign") - pl.col("x_end")) ** 2
                  + (pl.col("y") * pl.col("sign") - pl.col("y_end")) ** 2).sqrt(),
        )
    )

    camera = load_camera(mid)
    for off in OFFSETS:
        d = team_depth_at(tracking, players, losses, offset_s=off).join(
            losses.select("event_id", "third_end"), on="event_id"
        )
        d = d.join(camera, on="frame", how="left")
        has_cam = d["x_top_left"].is_not_null().to_numpy()
        corners = np.stack(
            [d.select(f"x_{c}", f"y_{c}").fill_null(0).to_numpy() for c in CORNERS], axis=1
        )
        in_view = in_camera_view(d.select("x", "y").to_numpy(), corners)
        rows.append(
            d.with_columns(
                match_id=pl.lit(mid),
                offset_s=pl.lit(off),
                in_view=pl.when(pl.Series(has_cam)).then(pl.Series(in_view)),
            ).select(
                "match_id", "event_id", "offset_s", "frame", "third_end", "player_id", "role",
                "depth_rank", "x", "y", "is_detected", "s_since_detected", "s_to_detected", "in_view",
            )
        )
    print(f"{mid}: {losses.height} losses")

df = pl.concat(rows)
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
df.write_parquet(PROCESSED_DIR / "gate1_depth.parquet")
chk = pl.concat(checks)

pl.Config.set_tbl_rows(30)
pl.Config.set_tbl_cols(12)
print("\n== Sanity: carrier distance tracking vs event end (m), detected carriers ==")
print(chk.filter("is_detected")["dist"].describe())

t0 = df.filter(pl.col("offset_s") == 0)
n_losses = t0.select("match_id", "event_id").n_unique()
print(f"\nLosses with tracking at t0: {n_losses}")
print(f"Losses where the losing team has < {K + 1} outfield players in frame:",
      t0.group_by("match_id", "event_id").len().filter(pl.col("len") <= K).height)

back = df.filter(pl.col("depth_rank") <= K)
print(f"\n== Back line ({K} deepest outfield) detected share, by offset and third ==")
print(back.group_by("offset_s", "third_end").agg(
    n=pl.struct("match_id", "event_id").n_unique(), detected=pl.col("is_detected").mean().round(3)
).sort("offset_s", "third_end"))

print("\n== Detected share by depth rank at t0 (1 = deepest), middle + attacking third ==")
ma = t0.filter(pl.col("third_end").is_in(["middle_third", "attacking_third"]))
print(ma.group_by("depth_rank").agg(detected=pl.col("is_detected").mean().round(3), n=pl.len()).sort("depth_rank"))

print("\n== Back-line players detected per loss at t0 (of 4) ==")
per_loss = (t0.filter(pl.col("depth_rank") <= K)
            .group_by("match_id", "event_id", "third_end").agg(n_det=pl.col("is_detected").sum()))
print(per_loss.group_by("third_end", "n_det").len().sort("third_end", "n_det"))
print("Clean subset (>= 3 of 4 detected) by third:")
print(per_loss.group_by("third_end").agg(clean=(pl.col("n_det") >= 3).sum(), total=pl.len()))

und = t0.filter((pl.col("depth_rank") <= K) & ~pl.col("is_detected"))
print("\n== Undetected back-line players at t0 ==")
print("in camera view (occluded) vs outside (off-screen):")
print(und.group_by("in_view").len())
print("seconds since last detected (quantiles):",
      [round(und["s_since_detected"].quantile(q), 1) for q in (0.25, 0.5, 0.75, 0.9)])
print("seconds until next detected (quantiles):",
      [round(und["s_to_detected"].quantile(q), 1) for q in (0.25, 0.5, 0.75, 0.9)])
print("null since/until (never seen earlier / later in period):",
      und["s_since_detected"].null_count(), und["s_to_detected"].null_count())

# Sanity plot: one attacking-third loss with mixed detection in the back line.
FIG_DIR.mkdir(exist_ok=True)
mixed = per_loss.filter((pl.col("third_end") == "attacking_third") & (pl.col("n_det") == 2)).sort("match_id", "event_id")
mid_ev, ev = mixed["match_id"][0], mixed["event_id"][0]
fr = t0.filter((pl.col("match_id") == mid_ev) & (pl.col("event_id") == ev))
frame = fr["frame"][0]
allp = load_tracking(mid_ev).filter(pl.col("frame") == frame).join(load_players(mid_ev), on="player_id")
cam = load_camera(mid_ev).filter(pl.col("frame") == frame)
pitch = Pitch(pitch_type="skillcorner", pitch_length=105, pitch_width=68, line_zorder=1)
fig, ax = pitch.draw(figsize=(9, 6))
quad = np.array([[cam[f"x_{c}"][0], cam[f"y_{c}"][0]] for c in CORNERS])
ax.fill(quad[:, 0], quad[:, 1], color="gold", alpha=0.15, label="camera view")
loss_team_id = allp.filter(pl.col("player_id") == fr["player_id"][0])["team_id"][0]
for team_in, colour in [(True, "tab:red"), (False, "tab:blue")]:
    sub = allp.filter((pl.col("team_id") == loss_team_id) == team_in)
    for det, marker in [(True, "o"), (False, "x")]:
        s = sub.filter(pl.col("is_detected") == det)
        ax.scatter(s["x"], s["y"], c=colour, marker=marker, s=80, zorder=3,
                   label=f"{'losing' if team_in else 'other'} team, {'detected' if det else 'estimated'}")
deep = fr.filter(pl.col("depth_rank") <= K)
ax.scatter(deep["x"], deep["y"], facecolors="none", edgecolors="black", s=300, zorder=4, label="back line (4 deepest)")
ax.legend(loc="upper left", fontsize=7, bbox_to_anchor=(0, -0.02), ncol=3)
ax.set_title(f"Match {mid_ev}, loss {ev}, frame {frame} (GK excluded from back line)")
fig.savefig(FIG_DIR / "gate1_sanity_frame.png", dpi=120, bbox_inches="tight")
print(f"\nSanity plot: {FIG_DIR / 'gate1_sanity_frame.png'}")
