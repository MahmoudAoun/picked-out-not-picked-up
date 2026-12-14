"""README figure 2: the cross card (PC12 + AO10), and with --options the candidate cards Mahmoud chose from.

Figure 2 is match 1874553, possession 8_641 (chosen 2026-12-15 from four options: the top threat was picked out
with nobody goal-side within 11 m and the best single change was an easy move). Chosen to illustrate the tool, not
as evidence. Needs 11 and 15. Run from the repo root:
    PYTHONPATH=. python notebooks/14_cross_cards.py [--options]
"""
import sys
from pathlib import Path

import polars as pl

from src.data.loading import PROCESSED_DIR, load_match_meta
from src.visualization.cross_card import cross_card

IN = PROCESSED_DIR / "crosses"
FIG2 = (1874553, "8_641")
crosses = pl.read_parquet(IN / "priority_crosses.parquet")
cands = pl.read_parquet(IN / "priority_candidates.parquet")
moves = pl.read_parquet(IN / "assignment_crosses.parquet")
table = pl.read_csv(PROCESSED_DIR / "priority_broken_crosses.csv", schema_overrides={"possession_id": pl.String})
n_broken, n = int(crosses["broken_4"].sum()), crosses.height
NOTE = f"The rule was broken in {n_broken} of {n} open-play crosses ({n_broken / n:.0%}). Example chosen to illustrate."


def draw(mid: int, pid: str, out: Path) -> None:
    f = (pl.col("match_id") == mid) & (pl.col("possession_id") == pid)
    row = crosses.filter(f).row(0, named=True) | table.filter(f).select("clock", "crossing_team", "defending_team").row(0, named=True)
    mv = moves.filter(f & pl.col("def_id").is_not_null())
    mv = mv.row(0, named=True) if mv.height else None
    if mv:
        nm = {q["id"]: q["short_name"] for q in load_match_meta(mid)["players"]}
        mv |= dict(def_name=nm[mv["def_id"]], att_name=nm[mv["att_id"]])
    cross_card(row, cands.filter(f), out, move=mv, note=NOTE)
    print(f"written: {out} (match {mid}, possession {pid}, {row['clock']})")


draw(*FIG2, Path("figures/fig2_cross_card.png"))
if "--options" in sys.argv:  # the options compared on 14-15 Dec
    picks = (table.join(crosses.select("match_id", "possession_id", "n_cand"), on=["match_id", "possession_id"])
             .filter(pl.col("well_observed") & pl.col("top_threat_picked_out") & (pl.col("shots") > 0) & (pl.col("n_cand") >= 3))
             .sort("xg", descending=True).head(3))
    for i, p in enumerate(picks.iter_rows(named=True), 1):
        draw(p["match_id"], p["possession_id"], Path(f"figures/fig2_cross_card_option{i}.png"))
