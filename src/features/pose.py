"""Where a player's head and body face, from SkillCorner body pose joints (PO3 in notes/crosses_definitions.md).

A player's `joints` is {name: {"xyz": [x, y, z], "p90_mae_cm": error}} or None. Directions are unit vectors on the
ground plane (x, y), in the same pitch coordinates as the tracking.
"""
import numpy as np

MAX_ERR_CM = 15.0  # gate per joint (the tutorial's gate)
SHOULDER_WIDTH_M = (0.25, 0.60)


def joint_xy(joints: dict | None, name: str, max_err: float = MAX_ERR_CM) -> np.ndarray | None:
    """Ground-plane position of one joint, or None if missing or its predicted error is above the gate."""
    if not joints or name not in joints or joints[name] is None:
        return None
    j = joints[name]
    if j.get("p90_mae_cm") is None or j["p90_mae_cm"] > max_err or j.get("xyz") is None:
        return None
    return np.asarray(j["xyz"][:2], dtype=float)


def _unit(v: np.ndarray) -> np.ndarray | None:
    n = float(np.hypot(*v))
    return None if n < 1e-6 else v / n


def head_direction(joints: dict | None, max_err: float = MAX_ERR_CM) -> np.ndarray | None:
    """From the midpoint of the ears to the nose; None unless nose and both ears pass the gate."""
    nose, le, re = (joint_xy(joints, k, max_err) for k in ("nose", "lEar", "rEar"))
    if nose is None or le is None or re is None:
        return None
    return _unit(nose - (le + re) / 2)


def body_direction(joints: dict | None, max_err: float = MAX_ERR_CM, width: tuple[float, float] = SHOULDER_WIDTH_M) -> np.ndarray | None:
    """Shoulder axis rotated by 90 degrees towards the side the nose is on; None if the gate or the width check fails."""
    ls, rs, nose = (joint_xy(joints, k, max_err) for k in ("lShoulder", "rShoulder", "nose"))
    if ls is None or rs is None or nose is None:
        return None
    axis = rs - ls
    if not width[0] <= float(np.hypot(*axis)) <= width[1]:
        return None
    perp = np.array([-axis[1], axis[0]])
    if np.dot(perp, nose - (ls + rs) / 2) < 0:
        perp = -perp
    return _unit(perp)


def angle_between(u: np.ndarray, v: np.ndarray) -> float:
    """Angle in degrees (0-180) between two ground-plane vectors."""
    a = np.arctan2(u[1], u[0]) - np.arctan2(v[1], v[0])
    return float(abs((np.degrees(a) + 180.0) % 360.0 - 180.0))
