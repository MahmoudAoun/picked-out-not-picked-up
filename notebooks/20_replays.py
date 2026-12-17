"""Tracking replays for the video (illustrations, not evidence; not part of run_all.py).

Four runners unmarked a second before the cross, chosen by hand on 17 Dec from the figure 2 cross and the gallery
cards, one per point the video makes:
  moreno    the figure 2 cross: within reach, nobody went; shot (the tool's example)
  may       within reach (a 1.1 m change), nobody went; goal
  goodwin   out of every defender's reach a second before; goal (he had to be picked up when the ball went wide)
  gillion   the race won: a defender got goal-side of him by the cross
Needs 16. Writes MP4s (GIFs if ffmpeg is missing) to figures/replays/ (not committed). Run from the repo root:
    PYTHONPATH=. python notebooks/20_replays.py [name ...]
"""
import sys
from pathlib import Path

import polars as pl

from src.data.loading import PROCESSED_DIR
from src.visualization.replay import replay

CASES = {  # name: (match_id, possession_id, runner's player_id)
    "moreno": (1996436, "8_505", 43829),
    "may": (2007721, "8_105", 38673),
    "goodwin": (1874553, "8_674", 51686),
    "gillion": (1886347, "8_131", 965685),
}
rev = pl.read_parquet(PROCESSED_DIR / "crosses" / "free_runners_review.parquet")
for name in sys.argv[1:] or CASES:
    m, p, q = CASES[name]
    r = rev.filter((pl.col("match_id") == m) & (pl.col("possession_id") == p) & (pl.col("player_id") == q)).row(0, named=True)
    out = replay(r, Path(f"figures/replays/{name}.mp4"))
    print(f"written: {out} ({r['runner']}, {r['crossing_team']} vs {r['defending_team']}, {r['time_end']})")
