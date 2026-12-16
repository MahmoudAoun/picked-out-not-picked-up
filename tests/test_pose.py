import numpy as np

from src.features.pose import angle_between, body_direction, head_direction, joint_xy


def _j(x, y, err=5.0):
    return {"xyz": [x, y, 1.6], "p90_mae_cm": err}


def _player(facing: str, err: float = 5.0) -> dict:
    """A player at the origin facing +y ('up') or +x ('right'), with ears, nose and shoulders."""
    if facing == "up":
        return {"nose": _j(0, 0.10, err), "lEar": _j(-0.08, 0, err), "rEar": _j(0.08, 0, err),
                "lShoulder": _j(-0.2, -0.05), "rShoulder": _j(0.2, -0.05)}
    return {"nose": _j(0.10, 0, err), "lEar": _j(0, 0.08, err), "rEar": _j(0, -0.08, err),
            "lShoulder": _j(-0.05, 0.2), "rShoulder": _j(-0.05, -0.2)}


def test_head_and_body_direction():
    assert np.allclose(head_direction(_player("up")), [0, 1])
    assert np.allclose(head_direction(_player("right")), [1, 0])
    assert np.allclose(body_direction(_player("up")), [0, 1])
    assert np.allclose(body_direction(_player("right")), [1, 0])


def test_gate_drops_uncertain_joints():
    assert head_direction(_player("up", err=20.0)) is None
    assert joint_xy(None, "nose") is None
    assert joint_xy({"nose": None}, "nose") is None
    narrow = _player("up") | {"lShoulder": _j(-0.05, -0.05), "rShoulder": _j(0.05, -0.05)}  # 0.10 m wide: implausible
    assert body_direction(narrow) is None


def test_angle_wraps():
    assert angle_between(np.array([1, 0]), np.array([0, 1])) == 90.0
    assert round(angle_between(np.array([-1, 0.01]), np.array([-1, -0.01])), 3) == round(2 * np.degrees(np.arctan(0.01)), 3)
    assert angle_between(np.array([1, 0]), np.array([-1, 0])) == 180.0
