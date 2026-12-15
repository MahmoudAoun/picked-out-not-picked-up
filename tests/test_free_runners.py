import numpy as np
import polars as pl

from src.features.free_runners import attackers_at, best_placed, defenders_at, lens_nearest, moment, momentum_deviation, status

# Team 1 attacks +x in period 1; goal centre at (52.5, 0). Box: x >= 36.0, |y| <= 20.16; FR2 zone: x >= 31.0.
META = {"home_team": {"id": 1}, "home_team_side": ["left_to_right", "right_to_left"], "pitch_length": 105}
PLAYERS = pl.DataFrame({
    "player_id": [9, 7, 8, 6, 4, 5, 20, 21, 22, 99],
    "team_id": [1, 1, 1, 1, 1, 1, 2, 2, 2, 2],
    "role": ["RW", "CF", "LW", "CM", "ST", "GK", "CB", "CB", "RB", "GK"],
})
CROSS = pl.DataFrame({"possession_id": ["p"], "t_d": [20], "team_id": [1], "period": [1], "carrier_id": [9]})  # T = frame 10


def frames(by_frame: dict[int, dict[int, tuple[float, float]]]) -> pl.DataFrame:
    rows = [(f, pid, x, y) for f, xy in by_frame.items() for pid, (x, y) in xy.items()]
    return pl.DataFrame({"frame": [r[0] for r in rows], "player_id": [r[1] for r in rows], "x": [r[2] for r in rows],
                         "y": [r[3] for r in rows], "is_detected": [True] * len(rows)})


def _brute(m, a, g, r, n=1200):
    """Nearest lens point by dense sampling (reference)."""
    rr, tt = np.meshgrid(np.linspace(0, r, n // 30), np.linspace(0, 2 * np.pi, 120))
    pts = a + np.c_[(rr * np.cos(tt)).ravel(), (rr * np.sin(tt)).ravel()]
    pts = pts[np.linalg.norm(pts - g, axis=1) <= np.linalg.norm(a - g)]
    return np.linalg.norm(pts - m, axis=1).min()


def test_lens_distance_matches_sampling():
    g = np.array([52.5, 0.0])
    rng = np.random.default_rng(0)
    for _ in range(40):
        a = np.array([rng.uniform(36, 50), rng.uniform(-15, 15)])
        m = a + rng.uniform(-9, 9, 2)
        d, p = lens_nearest(m[None], a[None], g[None], 4.0)
        assert abs(d[0] - _brute(m, a, g, 4.0)) < 0.15
        assert np.linalg.norm(p[0] - a) <= 4.0 + 1e-6 and np.linalg.norm(p[0] - g) <= np.linalg.norm(a - g) + 1e-6


def test_lens_inside_and_behind():
    g, a = np.array([52.5, 0.0]), np.array([40.0, 0.0])
    d, _ = lens_nearest(np.array([[42.0, 0.0]]), a[None], g[None], 4.0)  # goal-side, 2 m: inside
    assert d[0] == 0
    d, p = lens_nearest(np.array([[37.0, 0.0]]), a[None], g[None], 4.0)  # 3 m behind: must get level with him
    assert np.isclose(d[0], 3.0) and np.isclose(p[0, 0], 40.0)


def test_runners_move_at_two_metres_a_second_and_not_away_from_goal():
    # At T (frame 10): 7 runs at goal (4 m/s), 8 stands, 6 runs away from goal (4 m/s), 4 runs but is far out,
    # 9 is the crosser. Frames 5 and 7 give the 0.5 s and 0.3 s before T.
    still = {9: (45.0, 18.0), 8: (40.0, 8.0)}
    trk = frames({
        5: still | {7: (38.0, 0.0), 6: (42.0, -5.0), 4: (18.0, 0.0)},
        7: still | {7: (38.8, 0.0), 6: (41.2, -5.0), 4: (18.8, 0.0)},
        10: still | {7: (40.0, 0.0), 6: (40.0, -5.0), 4: (20.0, 0.0)},
    })
    a = attackers_at(moment(CROSS), trk, PLAYERS, META)
    got = dict(zip(a["player_id"].to_list(), a["is_runner"].to_list()))
    assert got == {7: True, 8: False, 6: False}
    r7 = a.filter(pl.col("player_id") == 7).row(0, named=True)
    assert np.isclose(r7["speed"], 4.0) and np.isclose(r7["closing_speed"], 4.0) and np.isclose(r7["vx"], 4.0)
    assert r7["t_d"] == 10 and r7["t_cross"] == 20 and r7["goal_x"] == 52.5


def test_status_marked_wrong_side_free():
    d = pl.DataFrame({"gs_d": [3.0, None, 6.0, None], "near_d": [3.0, 2.0, 5.0, None]})
    assert d.select(status(pl.col("gs_d"), pl.col("near_d")).alias("s"))["s"].to_list() == ["marked", "wrong side", "free", "free"]


def test_defenders_marker_and_movable():
    # 20 is next to the crosser (marker); 21 is near goal and moving (movable); 22 is 42 m from goal (not movable).
    pos = {9: (45.0, 18.0), 20: (44.0, 16.0), 22: (10.0, 0.0)}
    trk = frames({7: pos | {21: (45.0, 1.0)}, 10: pos | {21: (45.0, 0.0)}, 20: pos | {21: (45.0, -3.0)}})
    d = defenders_at(moment(CROSS), trk, PLAYERS, META)
    rows = {r["def_id"]: r for r in d.iter_rows(named=True)}
    assert set(rows) == {20, 21, 22}  # outfield only
    assert rows[20]["marker"] and not rows[20]["movable"]
    assert rows[21]["movable"] and np.isclose(rows[21]["mx"], 45.0) and np.isclose(rows[21]["my"], -10 / 3)
    assert not rows[22]["movable"]
    dev = momentum_deviation(d)  # 20 stands still (0); 21: momentum (45, -3.33), actually (45, -3); 22 too far from goal
    assert np.allclose(sorted(dev), [0.0, 1 / 3])


def _runner(x=40.0, y=0.0, vx=4.0, vy=0.0):
    return pl.DataFrame({"possession_id": ["p"], "player_id": [7], "x": [x], "y": [y], "vx": [vx], "vy": [vy], "goal_x": [52.5]})


def _defs(rows):
    return pl.DataFrame([{"possession_id": "p", "def_id": d, "x": x, "y": y, "mx": mx, "my": my, "movable": mv}
                         for d, x, y, mx, my, mv in rows])


NO_MARKS = pl.DataFrame(schema={"possession_id": pl.String, "def_id": pl.Int64, "player_id": pl.Int64, "standing": pl.Boolean})


def test_best_placed_takes_the_smallest_course_change():
    # The runner heads for (44, 0). 21's path already ends goal-side within 4 m of that (no change);
    # 22 would need a long move; 20 is closer but not movable.
    defs = _defs([(20, 41.0, 0.5, 44.5, 0.5, False), (21, 46.0, 0.0, 47.0, 0.0, True), (22, 41.0, 9.0, 41.0, 9.0, True)])
    out = best_placed(_runner(), defs, NO_MARKS, reach=2.2).row(0, named=True)
    assert out["def_id"] == 21 and out["shift"] == 0 and out["reachable"]
    assert out["instruction"] == "pick him up" and not out["leave_man"]  # 21 was 6 m from the runner at T


def test_best_placed_get_goal_side_reach_and_leave_your_man():
    # 21 is 1.4 m from the runner but behind him (not goal-side) and heading for (42, 1): about 2 m short of level.
    defs = _defs([(21, 39.0, 1.0, 42.0, 1.0, True)])
    out = best_placed(_runner(), defs, NO_MARKS, reach=2.2).row(0, named=True)
    assert out["instruction"] == "get goal-side" and 1.5 < out["shift"] < 2.2
    assert best_placed(_runner(), defs, NO_MARKS, reach=1.0)["instruction"][0] == "nobody could reach him"
    marks = pl.DataFrame({"possession_id": ["p"], "def_id": [21], "player_id": [8], "standing": [True]})
    assert best_placed(_runner(), defs, marks, reach=2.2)["leave_man"][0]
    nobody = best_placed(_runner(), _defs([(21, 39.0, 1.0, 42.0, 1.0, False)]), NO_MARKS, reach=2.2).row(0, named=True)
    assert nobody["def_id"] is None and nobody["instruction"] == "nobody could reach him"


def test_lens_polygon_is_the_goal_side_zone():
    from src.visualization.cross_card import lens_polygon

    a, g = np.array([10.0, 5.0]), np.array([52.5, 0.0])
    pts = lens_polygon(a, g, 4.0)
    assert len(pts) > 50
    assert np.all(np.hypot(*(pts - a).T) <= 4.0 + 1e-9)  # within 4 m of the attacker
    assert np.all(np.hypot(*(pts - g).T) <= np.hypot(*(a - g)) + 1e-9)  # and not farther from goal than him
    assert pts[:, 0].max() > a[0] + 3.9  # reaches towards goal


# --- DS: danger a second before (optimiser tests restored from commit 9d04623) -------------------------------
def test_plans_single_vs_coordinated():
    from src.features.free_runners import best_plans

    # Two attackers (danger 0.5, 0.3), nobody covered. Defender 0 can reach only attacker 0; defender 1 both.
    out = best_plans(np.array([0.5, 0.3]), np.array([False, False]), np.zeros((2, 2), dtype=bool),
                     np.array([[1.0, np.inf], [0.5, 1.5]]), rho=2.0)
    assert out["U_actual"] == 0.8 and np.isclose(out["U_single"], 0.3) and out["U_coord"] == 0
    assert out["moves_single"] == [(1, 0, 0.5)]  # tie on danger -> smaller shift
    assert sorted(m[:2] for m in out["moves_coord"]) == [(0, 0), (1, 1)]


def test_moving_a_defender_uncovers_his_man():
    from src.features.free_runners import best_plans

    # Defender 0 covers attacker 1 (danger 0.1); attacker 0 (0.4) is free and only defender 0 can reach him.
    out = best_plans(np.array([0.4, 0.1]), np.array([False, False]), np.array([[False, True]]), np.array([[1.0, 0.0]]), rho=2.0)
    assert np.isclose(out["U_actual"], 0.4) and np.isclose(out["U_single"], 0.1)


def test_independent_moves_can_collide():
    from src.features.free_runners import best_plans

    stay = np.array([[False, True, False], [False, False, True]])
    shift = np.array([[1.0, 0.0, np.inf], [1.0, np.inf, 0.0]])
    out = best_plans(np.array([0.5, 0.2, 0.2]), np.zeros(3, bool), stay, shift, rho=2.0)
    assert np.isclose(out["U_actual"], 0.5) and np.isclose(out["U_single"], 0.2) and np.isclose(out["U_coord"], 0.2)
    assert np.isclose(out["U_indep"], 0.4) and len(out["moves_indep"]) == 2


def test_coordinated_plan_skipped_when_too_many(monkeypatch):
    import src.features.free_runners as fr

    monkeypatch.setattr(fr, "MAX_COMBOS", 3)
    out = fr.best_plans(np.array([0.5, 0.3]), np.zeros(2, bool), np.zeros((2, 2), dtype=bool), np.ones((2, 2)), rho=2.0)
    assert out["U_coord"] is None and out["moves_coord"] is None and out["n_combos"] == 9 and np.isclose(out["U_single"], 0.3)


def test_lomo_displacement_recovers_linear_rule():
    from src.models.arrival import lomo_displacement

    rng = np.random.default_rng(1)
    F = np.c_[np.ones(200), rng.normal(size=(200, 2))]
    Y = F @ np.array([[0.5, 0.0], [1.2, 0.0], [0.0, 1.2]])
    assert np.allclose(lomo_displacement(F, Y, np.repeat(np.arange(10), 20)), Y)


def test_his_man_is_nearest_goal_side_within_8m():
    from src.features.free_runners import his_man

    pairs = pl.DataFrame({"possession_id": ["p"] * 5, "player_id": [1, 2, 3, 1, 2], "def_id": [10, 10, 10, 11, 11],
                          "dist": [6.0, 3.0, 1.0, 9.0, 5.0], "goal_side": [True, True, False, True, False]})
    out = {r["def_id"]: (r["man_id"], r["man_d"]) for r in his_man(pairs).iter_rows(named=True)}
    assert out == {10: (2, 3.0)}  # 3 is closer but not goal-side; defender 11: one too far, one not goal-side


def test_spot_xg_higher_closer_to_goal():
    from src.features.free_runners import spot_xg

    rng = np.random.default_rng(0)
    d = rng.uniform(3, 30, 400)
    shots = pl.DataFrame({"match_id": np.repeat([1, 2], 200), "dist": d, "angle": 7.32 / d,
                          "goal": rng.uniform(size=400) < 1 / (1 + np.exp(0.3 * d - 1))})
    p = spot_xg(np.array([47.0, 35.0, 60.0]), np.zeros(3), np.full(3, 52.5), np.array([1, 1, 2]), shots)
    assert p[0] > p[1] and p[2] > p[0]  # 5.5 m beats 17.5 m; behind the line is moved to 0.5 m in front
