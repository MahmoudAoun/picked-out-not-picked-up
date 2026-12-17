"""README figure 2: the runner card (FR1-FR7), and with --options the candidate cards Mahmoud chooses from.

Options rule (fixed 2026-12-15 before drawing): well-observed (runner and his 3 nearest defenders detected a second
before the cross), unmarked a second before, picked out and still free at the cross, a defender could reach him,
and he shot; highest xG first; three cards. Mahmoud chose option 3 (N. Moreno, Auckland FC vs Macarthur FC, 54:53)
on 15 Dec. The chosen card illustrates the tool, it is not evidence.
Gallery (--gallery, fixed 2026-12-15 before drawing; for the video and for coaches, not evidence): every goal by a
runner unmarked a second before; the fastest well-observed runner who was picked up by the cross and picked out; the
well-observed "get goal-side" runner, picked out and still free, with the highest xG; every picked-out runner whose
best-placed defender would have had to leave a man standing still. Written to figures/gallery/ (not committed).
Danger cards (--danger, fixed 2026-12-15 before drawing; step 17 overlays: threat a second before, each defender's man,
danger left open): the figure 2 cross; the well-observed cross with the highest xG where step 17's single move makes a
defender leave his man for an unmarked runner and step 16 names the same defender; the same for a defender who should
get tighter on his own man and did not (not Moreno). Added after drawing (15 Dec, logged): the leave-man card can be a
defender already next to the runner on the wrong side, so a fourth card takes the same rule restricted to real switches
(defender not within 4 m of the runner). Written to figures/gallery/ (not committed).
Figure 2 also says how the defence was set (step 18: SkillCorner's defending phase, defenders running back).
Needs 16 and 18 (and 17 for --danger). Run from the repo root:
    PYTHONPATH=. python notebooks/14_cross_cards.py [--options] [--gallery] [--danger]
"""
import sys
from pathlib import Path

import polars as pl

from src.data.loading import PROCESSED_DIR
from src.visualization.card_v2 import runner_card_v2
from src.visualization.cross_card import runner_card

IN = PROCESSED_DIR / "crosses"
FIG2: tuple[int, str, int] | None = (1996436, "8_505", 43829)  # (match_id, possession_id, runner): N. Moreno, option 3, chosen 15 Dec
rev = pl.read_parquet(IN / "free_runners_review.parquet")
free = pl.read_parquet(IN / "free_runners.parquet")
n_un = free.filter(pl.col("status") != "marked").height
NOTE = (f"{n_un} of {free.height} runners were unmarked a second before the cross; for {rev['reachable'].mean():.0%} of them a defender "
        f"could have reached the zone with a course change defenders make 95% of the time. Example chosen to illustrate.")


def draw(r: dict, out: Path, **kw) -> None:
    runner_card(r, out, note=NOTE, **kw)
    print(f"written: {out} (match {r['match_id']}, possession {r['possession_id']}, runner {r['runner']}, {r['time_end']})")


PHASE = {"low_block": "a low block", "medium_block": "a medium block", "high_block": "a high block", "defending_transition": "a transition",
         "defending_quick_break": "a quick break", "defending_direct": "a direct attack", "chaotic": "chaotic play"}
if FIG2 is not None:
    m, p, q = FIG2
    cc = pl.read_parquet(IN / "counter_check.parquet").filter((pl.col("match_id") == m) & (pl.col("possession_id") == p)).row(0, named=True)
    # version 2 design (legend, short text), chosen by Mahmoud 17 Dec; version 1 drew runner_card(..., extra=<defence line>)
    r2 = rev.filter((pl.col("match_id") == m) & (pl.col("possession_id") == p) & (pl.col("player_id") == q)).row(0, named=True)
    runner_card_v2(r2, Path("figures/fig2_cross_card.png"), text="short",
                   context=f"against {PHASE.get(cc['def_phase'], 'an unlabelled phase')} (SkillCorner's label)")
    print(f"written: figures/fig2_cross_card.png (match {m}, possession {p}, runner {r2['runner']}, {r2['time_end']}); "
          f"{cc['n_back']} of {cc['n_def']} outfield defenders running back")
else:
    print("figure 2 not chosen yet: run with --options")
if "--options" in sys.argv:
    picks = (rev.filter(pl.col("is_detected") & pl.col("near3_det").fill_null(False) & pl.col("targeted") & ~pl.col("marked_x")
                        & pl.col("reachable") & pl.col("runner_shot"))
             .sort("runner_xg", descending=True).head(3))
    for i, r in enumerate(picks.iter_rows(named=True), 1):
        draw(r, Path(f"figures/fig2_cross_card_option{i}.png"))
if "--gallery" in sys.argv:
    wo = pl.col("is_detected") & pl.col("near3_det").fill_null(False)
    cases = [
        ("goal", rev.filter(pl.col("runner_goal")).sort("match_id", "possession_id")),
        ("picked_up_in_time", rev.filter(wo & pl.col("marked_x") & pl.col("targeted")).sort("speed", descending=True).head(1)),
        ("get_goal_side", rev.filter(wo & (pl.col("instruction") == "get goal-side") & pl.col("targeted") & ~pl.col("marked_x"))
         .sort("runner_xg", descending=True).head(1)),
        ("leave_your_man", rev.filter(pl.col("leave_man") & pl.col("targeted"))),
    ]
    for kind, d in cases:
        for i, r in enumerate(d.iter_rows(named=True), 1):
            draw(r, Path(f"figures/gallery/{kind}_{i}.png"))
if "--danger" in sys.argv:
    dc = pl.read_parquet(IN / "danger_crosses.parquet")
    da = pl.read_parquet(IN / "danger_attackers.parquet")
    dm = pl.read_parquet(IN / "danger_men.parquet")
    key = ["match_id", "possession_id"]
    wo = pl.col("is_detected") & pl.col("near3_det").fill_null(False)
    # step 17's move matches step 16's best-placed defender for that runner, so both texts describe the same move
    pair = dc.join(rev.filter(wo).select(key + [pl.col("player_id").alias("move_att"), pl.col("def_id").alias("move_def"), "runner"]),
                   on=key + ["move_att", "move_def"], how="inner")
    leave = pair.filter(pl.col("leaves_man")).sort("cross_xg", descending=True).head(1)
    switch = (pair.filter(pl.col("leaves_man") & ~((pl.col("move_def_d") <= 4.0) & ~pl.col("move_def_gs")))
              .sort("cross_xg", descending=True).head(1))
    tight = (pair.filter((pl.col("man_id") == pl.col("move_att")) & ~pl.col("move_happened").fill_null(False)
                         & ~((pl.col("match_id") == FIG2[0]) & (pl.col("possession_id") == FIG2[1])))
             .sort("cross_xg", descending=True).head(1))
    fig2 = dc.filter((pl.col("match_id") == FIG2[0]) & (pl.col("possession_id") == FIG2[1]))
    for kind, c in [("danger_fig2", fig2), ("danger_leave_man", leave), ("danger_switch", switch), ("danger_tighten", tight)]:
        if c.height == 0:
            print(f"{kind}: no cross meets the rule")
            continue
        c = c.row(0, named=True)
        f = (pl.col("match_id") == c["match_id"]) & (pl.col("possession_id") == c["possession_id"])
        r = rev.filter(f & (pl.col("player_id") == c["move_att"])).row(0, named=True)
        threat = dict(da.filter(f).select("player_id", "threat").iter_rows())
        men = dict(dm.filter(f).select("def_id", "man_id").iter_rows())
        if c["man_id"] is None:
            own = f"{c['move_defender']} had no man of his own (nobody he was goal-side of within 8 m)."
        elif c["man_id"] == c["move_att"]:
            own = f"{c['move_attacker']} was already {c['move_defender']}'s man: the change is to get tighter on him."
        elif c["move_def_d"] <= 4.0 and not c["move_def_gs"]:
            own = (f"{c['move_defender']} is already next to {c['move_attacker']} ({c['move_def_d']:.1f} m) but on the wrong side; the "
                   f"attacker he is goal-side of is {c['his_man']}. The change is to get goal-side of {c['move_attacker']}, not to switch.")
        else:
            own = (f"{c['move_defender']}'s own man was {c['his_man']} ({'standing still' if c['man_standing'] else 'running'}); "
                   f"the change means leaving him for {c['move_attacker']}.")
        extra = (f"Danger, as read a second before: the top threat is {c['top_threat']} ({threat[c['top_threat_id']]:.0%}). If every defender "
                 f"carries on, {c['U_carry'] / c['D']:.0%} of the cross's danger is left open; with this one change, {c['U_single'] / c['D']:.0%}. {own}")
        draw(r, Path(f"figures/gallery/{kind}.png"), threat=threat, men=men, extra=extra,
             own_man=c["man_id"] if c["leaves_man"] and not (c["move_def_d"] <= 4.0 and not c["move_def_gs"]) else None)
