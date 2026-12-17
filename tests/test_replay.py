from src.visualization.replay import _at, _ball_at, captions


def test_at_interpolates_and_falls_back():
    pos = {10: {1: (0.0, 0.0, True), 2: (5.0, 5.0, True)}, 11: {1: (1.0, 2.0, False)}}
    mid = _at(pos, 10.5)
    assert mid[1][:2] == (0.5, 1.0) and mid[1][2] is False  # observed only if both ends are
    assert mid[2] == (5.0, 5.0, True)  # missing in one frame: nearest known position
    assert _at(pos, 12.0)[1] == (1.0, 2.0, False)  # past the end: last frame


def test_ball_at():
    ball = {3: (0.0, 0.0, 0.0), 4: (2.0, 4.0, 1.0)}
    assert _ball_at(ball, 3.5) == (1.0, 2.0, 0.5)
    assert _ball_at(ball, 4.5) == (2.0, 4.0, 1.0)
    assert _ball_at(ball, 9.0) is None


def test_captions_reachable_and_out_of_reach():
    r = dict(runner="A", best_placed_defender="B", gs_d=5.2, status="free", near_id=None, near_d=None, reachable=True, shift=1.9,
             marked_x=False, gs_d_x=5.6, targeted=True, next_touch="the runner", runner_shot=True, runner_xg=0.32, runner_goal=False,
             crossing_team="X", defending_team="Y", time_end="54:53.8", speed=5.9)
    c = captions(r, {})
    assert "1.9 m change of course" in c["move"][1] and "still free" in c["cross"][0] and "xG 0.32" in c["after"][0]
    c2 = captions({**r, "reachable": False, "shift": 2.6, "gs_d": None}, {})
    assert "Nobody can reach him" in c2["move"][1] and c2["freeze"][1].startswith("No defender goal-side")
