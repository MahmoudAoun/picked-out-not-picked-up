import polars as pl

from src.features.priority import box_candidates, candidate_coverage, candidate_defender_pairs, diagnose, is_covered

# Team 1 attacks +x in period 1; goal centre at (52.5, 0). Box: x >= 36.0, |y| <= 20.16.
META = {"home_team": {"id": 1}, "home_team_side": ["left_to_right", "right_to_left"], "pitch_length": 105}
PLAYERS = pl.DataFrame({
    "player_id": [9, 7, 8, 6, 5, 20, 21, 22, 99],
    "team_id": [1, 1, 1, 1, 1, 2, 2, 2, 2],
    "role": ["RW", "CF", "LW", "CM", "GK", "CB", "CB", "RB", "GK"],
})
CROSS = pl.DataFrame({"possession_id": ["p"], "t_d": [0], "team_id": [1], "period": [1], "carrier_id": [9]})


def frame(xy: dict[int, tuple[float, float]]) -> pl.DataFrame:
    return pl.DataFrame({"frame": [0] * len(xy), "player_id": list(xy), "x": [v[0] for v in xy.values()],
                         "y": [v[1] for v in xy.values()], "is_detected": [True] * len(xy)})


def test_candidates_are_outfield_attackers_near_the_box_except_the_crosser():
    # 9 crosser (in box), 7 in box, 8 1.5 m outside the box edge, 6 far out, 5 own GK, 20 a defender.
    trk = frame({9: (45.0, 18.0), 7: (45.0, 0.0), 8: (34.5, 5.0), 6: (20.0, 0.0), 5: (50.0, 0.0), 20: (46.0, 0.0)})
    c = box_candidates(CROSS, trk, PLAYERS, META)
    assert sorted(c["player_id"].to_list()) == [7, 8]


def test_coverage_needs_a_goal_side_defender_within_radius():
    # 7 at x=40: defender 20 at x=43 (goal-side, 3 m). 8 at x=40, y=10: defender 21 at x=38 (2 m, NOT goal-side).
    trk = frame({9: (45.0, 18.0), 7: (40.0, 0.0), 8: (40.0, 10.0), 20: (43.0, 0.0), 21: (38.0, 10.0), 99: (52.0, 0.0)})
    c = box_candidates(CROSS, trk, PLAYERS, META)
    pairs = candidate_defender_pairs(c, trk, PLAYERS, META)
    assert 99 not in pairs["def_id"].to_list()  # GK excluded
    cov = candidate_coverage(pairs).sort("player_id")
    assert cov["gs_d"][0] == 3.0 and cov["near_id"][1] == 21 and cov["near_d"][1] == 2.0
    covered = cov.select(is_covered(pl.col("gs_d"), 4.0))["gs_d"].to_list()
    assert covered == [True, False]  # 8's goal-side defender (20) is ~10.4 m away
    assert cov.select(is_covered(pl.col("gs_d"), 2.5))["gs_d"].to_list() == [False, False]


def test_no_goal_side_defender_is_not_covered():
    cov = pl.DataFrame({"gs_d": [None, 1.0]}, schema={"gs_d": pl.Float64})
    assert cov.select(is_covered(pl.col("gs_d")))["gs_d"].to_list() == [False, True]


def test_diagnosis_categories():
    # Top threat 7 at (40, 0). Defender 20 is nearest to 7 and goal-side within 4 m of 8 -> covering a lower threat.
    trk = frame({9: (45.0, 18.0), 7: (40.0, 0.0), 8: (40.0, 8.0), 20: (42.0, 6.0)})
    c = box_candidates(CROSS, trk, PLAYERS, META)
    pairs = candidate_defender_pairs(c, trk, PLAYERS, META)
    cov = candidate_coverage(pairs)
    top = cov.filter(pl.col("player_id") == 7)
    assert diagnose(top, pairs)["diagnosis"][0] == "covering a lower threat"
    # Same, but 20 stands in space away from 8 -> covering space.
    trk2 = frame({9: (45.0, 18.0), 7: (40.0, 0.0), 8: (40.0, 15.0), 20: (42.0, 6.0)})
    c2 = box_candidates(CROSS, trk2, PLAYERS, META)
    p2 = candidate_defender_pairs(c2, trk2, PLAYERS, META)
    assert diagnose(candidate_coverage(p2).filter(pl.col("player_id") == 7), p2)["diagnosis"][0] == "covering space"
    # Nobody within 10 m -> no defender near.
    trk3 = frame({9: (45.0, 18.0), 7: (40.0, 0.0), 20: (20.0, 0.0)})
    c3 = box_candidates(CROSS, trk3, PLAYERS, META)
    p3 = candidate_defender_pairs(c3, trk3, PLAYERS, META)
    assert diagnose(candidate_coverage(p3), p3)["diagnosis"][0] == "no defender near"
