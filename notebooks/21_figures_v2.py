"""Version 2 of the README figures, next to version 1 for comparison (17 Dec; not part of run_all.py until chosen).

Writes figures/v2/fig1_v2.png, fig2_v2_short_text.png (pitch + short text panel) and fig2_v2_video.png (16:9, pitch
only, title above). Same data and the same figure 2 cross (N. Moreno) as version 1. Needs 07, 16 and 18.
    PYTHONPATH=. python notebooks/21_figures_v2.py
"""
from pathlib import Path

import polars as pl

from src.data.loading import PROCESSED_DIR
from src.visualization.card_v2 import runner_card_v2, three_steps_v2

IN = PROCESSED_DIR / "crosses"
OUT = Path("figures/v2")
M, P, Q = 1996436, "8_505", 43829  # figure 2 cross, as in 14_cross_cards.py
PHASE = {"low_block": "a low block", "medium_block": "a medium block", "high_block": "a high block"}

three_steps_v2(pl.read_parquet(IN / "confirmation_runs.parquet"), pl.read_parquet(IN / "free_runners.parquet"), OUT / "fig1_v2.png")
rev = pl.read_parquet(IN / "free_runners_review.parquet")
r = rev.filter((pl.col("match_id") == M) & (pl.col("possession_id") == P) & (pl.col("player_id") == Q)).row(0, named=True)
cc = pl.read_parquet(IN / "counter_check.parquet").filter((pl.col("match_id") == M) & (pl.col("possession_id") == P)).row(0, named=True)
context = f"against {PHASE.get(cc['def_phase'], 'an unsettled defence')} (SkillCorner's label)"
runner_card_v2(r, OUT / "fig2_v2_short_text.png", text="short", context=context)
runner_card_v2(r, OUT / "fig2_v2_video.png", text="none", context=context, dpi=150)
print(f"written: {OUT}/fig1_v2.png, fig2_v2_short_text.png, fig2_v2_video.png")
