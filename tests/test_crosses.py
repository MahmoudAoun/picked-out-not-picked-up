import numpy as np
import polars as pl

from src.features.crosses import (
    add_speed, attack_sign_expr, delivery_positions, detect_releases, duel_frames, duel_summary,
)
from src.models.logistic import auc, fit_logistic, match_bootstrap, predict_logistic
from src.models.xg import goal_angle, in_triangle

META = {"home_team": {"id": 1}, "home_team_side": ["left_to_right", "right_to_left"], "pitch_length": 105}


def test_attack_sign_flips_by_team_and_period():
    df = pl.DataFrame({"team_id": [1, 1, 2, 2], "period": [1, 2, 1, 2]})
    assert df.select(attack_sign_expr(META))["literal"].to_list() == [1.0, -1.0, -1.0, 1.0]


def test_speed_of_constant_velocity_runner():
    t = pl.DataFrame({"frame": list(range(10)), "period": [1] * 10, "player_id": [5] * 10,
                      "x": [0.5 * i for i in range(10)], "y": [0.0] * 10, "is_detected": [True] * 10})
    s = add_speed(t)["speed"].to_list()
    assert s[0] is None
    assert np.allclose(s[2:8], 5.0)  # 0.5 m per frame at 10 Hz


def test_release_detected_when_ball_leaves_carrier_fast():
    # Carrier stands at x=0; ball sits at his feet for 3 frames, then flies off at 20 m/s.
    ball = pl.DataFrame({"frame": [0, 1, 2, 3, 4], "period": [1] * 5, "x": [0.2, 0.2, 0.2, 2.2, 4.2], "y": [0.0] * 5})
    track = pl.DataFrame({"frame": [0, 1, 2, 3, 4] * 2, "player_id": [9] * 5 + [8] * 5,
                          "x": [0.0] * 5 + [30.0] * 5, "y": [0.0] * 10})
    rel = detect_releases(ball, track)
    assert rel["frame"].to_list() == [2] and rel["carrier_id"][0] == 9


def test_duel_goal_side_and_nearest():
    # Team 1 attacks +x in period 1 (goal at x=52.5). Runner at x=40; defender A at x=45 (goal-side), B at x=38.
    runs = pl.DataFrame({"run_id": ["r"], "runner_id": [7], "team_id": [1], "period": [1], "lo": [0], "hi": [0]})
    track = pl.DataFrame({"frame": [0, 0, 0], "player_id": [7, 20, 21], "x": [40.0, 45.0, 38.0], "y": [0.0, 0.0, 0.0],
                          "is_detected": [True, True, True]})
    players = pl.DataFrame({"player_id": [7, 20, 21], "team_id": [1, 2, 2], "role": ["CF", "CB", "CM"]})
    f = duel_frames(runs, track, players, META)
    assert f.sort("player_id")["goal_side"].to_list() == [True, False]
    s = duel_summary(f)
    assert s["gs1_id"][0] == 20 and s["gs1_d"][0] == 5.0 and s["closest_opp_d"][0] == 2.0


def test_goal_angle_and_triangle():
    assert np.isclose(goal_angle(np.array([41.5]), np.array([0.0]), 52.5)[0], 2 * np.arctan(3.66 / 11))
    pts = np.array([[47.0, 0.0], [47.0, 5.0]])
    inside = in_triangle(pts, np.array([41.5, 0.0]), np.array([52.5, 3.66]), np.array([52.5, -3.66]))
    assert inside.tolist() == [True, False]


def test_logistic_recovers_direction():
    rng = np.random.default_rng(0)
    x = rng.normal(size=(2000, 1))
    y = (rng.random(2000) < 1 / (1 + np.exp(-(2 * x[:, 0] - 1)))).astype(float)
    model = fit_logistic(x, y, l2=0.01)
    assert model[0][1] > 0
    assert auc(y, predict_logistic(model, x)) > 0.8


def test_match_bootstrap_resamples_whole_groups():
    values = np.array([1.0, 1.0, 5.0])
    groups = np.array([0, 0, 1])
    boots = match_bootstrap(values, groups, lambda idx: values[idx].mean(), n=200)
    # Every resample is built from whole matches, so only these means are possible.
    assert set(np.round(boots, 6)) <= {1.0, 5.0, round(7 / 3, 6), 3.0, round(11 / 3, 6)}


def test_delivery_positions_near_post_sign():
    # Team 1 attacks +x in period 1. Crosser wide on y=-30; runner at y=-3 is on the crosser's side (near post).
    runs = pl.DataFrame({"run_id": ["r"], "runner_id": [7], "carrier_id": [11], "team_id": [1], "period": [1], "t_d": [5]})
    track = pl.DataFrame({"frame": [5, 5], "player_id": [7, 11], "x": [45.0, 40.0], "y": [-3.0, -30.0]})
    out = delivery_positions(runs, track, META).row(0, named=True)
    assert out["runner_y_rel"] == 3.0 and out["crosser_y_abs"] == 30.0 and out["runner_x"] == 45.0
