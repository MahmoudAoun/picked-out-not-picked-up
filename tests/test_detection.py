import numpy as np
import polars as pl

from src.features.detection import add_staleness, in_camera_view, team_depth_at

PLAYERS = pl.DataFrame(
    {
        "player_id": [1, 2, 3, 4],
        "team_id": [10, 10, 10, 20],
        "role": ["GK", "CB", "CM", "CF"],
        "position_group": ["Goalkeeper", "Central Defender", "Midfield", "Center Forward"],
    }
)


def _frame(xs: dict[int, float], frame: int = 100) -> pl.DataFrame:
    return pl.DataFrame(
        {
            "frame": [frame] * len(xs),
            "period": [1] * len(xs),
            "player_id": list(xs),
            "x": list(xs.values()),
            "y": [0.0] * len(xs),
            "is_detected": [True] * len(xs),
        }
    )


def _loss(side: str) -> pl.DataFrame:
    return pl.DataFrame({"event_id": ["e1"], "frame": [100], "team_id": [10], "attacking_side": [side]})


def test_depth_rank_follows_attacking_side_and_drops_gk():
    tracking = _frame({1: -50.0, 2: -30.0, 3: 10.0, 4: -40.0})
    ltr = team_depth_at(tracking, PLAYERS, _loss("left_to_right")).sort("depth_rank")
    assert ltr["player_id"].to_list() == [2, 3]  # GK and opponent excluded; CB deepest
    rtl = team_depth_at(tracking, PLAYERS, _loss("right_to_left")).sort("depth_rank")
    assert rtl["player_id"].to_list() == [3, 2]  # own goal at +x, so CM is deepest


def test_staleness_counts_seconds_since_and_until_detection():
    tracking = pl.DataFrame(
        {
            "frame": [0, 1, 2, 3, 4],
            "period": [1] * 5,
            "player_id": [7] * 5,
            "x": [0.0] * 5,
            "y": [0.0] * 5,
            "is_detected": [True, False, False, True, False],
        }
    )
    out = add_staleness(tracking)
    assert out["s_since_detected"].to_list() == [0.0, 0.1, 0.2, 0.0, 0.1]
    assert out["s_to_detected"].to_list() == [0.0, 0.2, 0.1, 0.0, None]


def test_in_camera_view_square():
    square = np.array([[[-1, 1], [-1, -1], [1, -1], [1, 1]]] * 3, dtype=float)
    pts = np.array([[0, 0], [2, 0], [0.5, -0.9]])
    assert in_camera_view(pts, square).tolist() == [True, False, True]
