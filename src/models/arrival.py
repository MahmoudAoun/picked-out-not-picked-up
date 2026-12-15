"""Where will an attacker be when the ball arrives? (AO2 at the cross; DS3 a second before, notebooks/17)

Linear model of the displacement up to the ball's arrival, in the attacking frame with y positive on the
crosser's side, fitted leave-one-match-out. Uses tracking up to the moment of the decision only.
"""
import numpy as np


def arrival_design(x0: np.ndarray, y0: np.ndarray, v_now: np.ndarray, v_before: np.ndarray, half: np.ndarray,
                   crosser_x: np.ndarray, crosser_y_abs: np.ndarray) -> np.ndarray:
    """Design matrix: intercept, velocity over the last 0.5 s and the 0.5 s before (x, y), position relative to the
    goal line, distance to the goal centre, crosser position."""
    return np.c_[np.ones(len(x0)), v_now, v_before, x0 - half, y0, np.hypot(half - x0, y0), crosser_x - half, crosser_y_abs]


def lomo_displacement(F: np.ndarray, Y: np.ndarray, groups: np.ndarray) -> np.ndarray:
    """Held-out predicted displacement (n, 2): least squares fitted on the other matches."""
    out = np.empty_like(Y, dtype=float)
    for g in np.unique(groups):
        te = groups == g
        beta, *_ = np.linalg.lstsq(F[~te], Y[~te], rcond=None)
        out[te] = F[te] @ beta
    return out
