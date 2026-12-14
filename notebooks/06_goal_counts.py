"""Goal counts: reconcile match scores with event labels, and count goals that follow crosses.

Sources: `match.json` scores and per-player goals/own goals; `player_possession` shots with
`game_interruption_after == goal_for`; two label quirks found by hand (2026-12-10, see decisions.md):
an own goal labelled `goal_against` on the attacker's shot, and a goal whose label sits on the pass
before the shot (that shot then carries `game_interruption_before == goal_for`).
Needs the outputs of 03_gates_crosses.py. Run from the repo root:
    PYTHONPATH=. python notebooks/06_goal_counts.py
"""
import polars as pl

from src.data.loading import FPS, PROCESSED_DIR, load_events, load_match_meta, match_ids

WINDOW_S = 10
# Shot that scored but whose `goal_for` label sits on the previous event (checked by hand: match 1925299).
LABEL_ON_ASSIST = {(1925299, "8_790")}

scores, shots = [], []
for mid in match_ids():
    meta = load_match_meta(mid)
    scores.append(dict(
        match_id=mid,
        score=meta["home_team_score"] + meta["away_team_score"],
        player_goals=sum(p.get("goal") or 0 for p in meta["players"]),
        own_goals=sum(p.get("own_goal") or 0 for p in meta["players"]),
    ))
    ev = load_events(mid)
    shots.append(ev.filter((pl.col("event_type") == "player_possession") & (pl.col("end_type") == "shot")).select(
        pl.lit(mid).alias("match_id"),
        pl.col("event_id").alias("shot_id"),
        pl.col("team_id").alias("shot_team"),
        pl.col("period").alias("shot_period"),
        pl.col("frame_end").alias("shot_frame"),
        pl.col("game_interruption_after").alias("after"),
    ))
scores, shots = pl.DataFrame(scores), pl.concat(shots)
shots = shots.with_columns(
    (pl.col("after") == "goal_for").fill_null(False).alias("goal_label"),
    (
        (pl.col("after") == "goal_for")
        | (pl.col("after") == "goal_against")  # own goal off the attacker's shot (2016236)
        | pl.struct("match_id", "shot_id").map_elements(lambda r: (r["match_id"], r["shot_id"]) in LABEL_ON_ASSIST, return_dtype=pl.Boolean)
    ).fill_null(False).alias("goal"),
)

tot = scores.sum()
print("== Goals in the 20 matches ==")
print(f"match scores {tot['score'][0]} = player goals {tot['player_goals'][0]} + own goals {tot['own_goals'][0]}")
print(f"shots labelled goal_for {int(shots['goal_label'].sum())}; shots that scored after the two fixes {int(shots['goal'].sum())}")
per = scores.join(shots.group_by("match_id").agg(pl.col("goal").sum().alias("goal_shots")), on="match_id")
gap = per.filter(pl.col("score") != pl.col("goal_shots")).sort("match_id")
print("matches where scored shots != score:", gap.select("match_id", "score", "goal_shots").to_dicts())

print(f"\n== Shots and goals by the crossing team within {WINDOW_S} s of t_d ==")
sits = pl.read_parquet(PROCESSED_DIR / "crosses" / "S_situations.parquet")
runs = pl.read_parquet(PROCESSED_DIR / "crosses" / "S_runs.parquet")
sits = sits.join(runs.group_by("match_id", "possession_id").agg(pl.col("lead_to_goal").any().alias("sc_lead_to_goal")),
                 on=["match_id", "possession_id"])
link = sits.join(shots, on="match_id").filter(
    (pl.col("shot_team") == pl.col("team_id"))
    & (pl.col("shot_period") == pl.col("period"))
    & pl.col("shot_frame").is_between(pl.col("t_d"), pl.col("t_d") + WINDOW_S * FPS)
)
sets = {
    "all cross situations": sits,
    "open play (phase != set_play)": sits.filter(pl.col("phase") != "set_play"),
    "delivered open-play crosses (also ends in a pass)": sits.filter((pl.col("phase") != "set_play") & (pl.col("end_type") == "pass")),
}
n_goals = int(tot["score"][0])
for name, sub in sets.items():
    lk = link.join(sub.select("match_id", "possession_id"), on=["match_id", "possession_id"], how="semi")
    g = lk.filter(pl.col("goal"))
    n_g = g.select("match_id", "shot_id").unique().height
    print(f"[{name}] situations {sub.height}")
    print(f"  distinct shots {lk.select('match_id', 'shot_id').unique().height} "
          f"(situations followed by a shot {lk.select('match_id', 'possession_id').unique().height})")
    print(f"  distinct goals {n_g} = {n_g / n_goals:.0%} of {n_goals} "
          f"(situations followed by a goal {g.select('match_id', 'possession_id').unique().height}; "
          f"SkillCorner lead_to_goal situations {int(sub['sc_lead_to_goal'].sum())})")
