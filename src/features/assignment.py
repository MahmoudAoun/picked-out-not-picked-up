"""Assignment optimiser (AO1-AO8 in notes/crosses_definitions.md): what was physically possible in the last second.

Geometry is in any fixed 2-D frame (metres). Goal-side of attacker a = closer than a to the goal centre g (D6),
so the region where a defender covers a is the lens: within `radius` of a and within |a - g| of g.
"""
import itertools

import numpy as np

MAX_COMBOS = 500_000


def lens_nearest(m: np.ndarray, a: np.ndarray, g: np.ndarray, radius: float) -> tuple[np.ndarray, np.ndarray]:
    """Nearest point to each m of the goal-side lens of attacker a, and its distance (0 inside the lens).

    m, a, g: arrays of shape (n, 2). Returns (dist (n,), point (n, 2)).
    """
    m, a, g = (np.atleast_2d(np.asarray(v, dtype=float)) for v in (m, a, g))
    m, a, g = np.broadcast_arrays(m, a, g)
    r_g = np.linalg.norm(a - g, axis=1)
    cands, valid = [m], [(np.linalg.norm(m - a, axis=1) <= radius + 1e-9) & (np.linalg.norm(m - g, axis=1) <= r_g + 1e-9)]

    def unit(v: np.ndarray) -> np.ndarray:
        n = np.linalg.norm(v, axis=1, keepdims=True)
        return np.divide(v, n, out=np.zeros_like(v), where=n > 0)

    c1 = a + radius * unit(m - a)  # nearest point of the disc around a
    cands.append(c1)
    valid.append(np.linalg.norm(c1 - g, axis=1) <= r_g + 1e-9)
    c2 = g + r_g[:, None] * unit(m - g)  # nearest point of the goal-side disc
    cands.append(c2)
    valid.append(np.linalg.norm(c2 - a, axis=1) <= radius + 1e-9)
    # corners: intersections of the two circles (centres |a - g| = r_g apart)
    with np.errstate(divide="ignore", invalid="ignore"):
        along = radius**2 / (2 * r_g)
        h = np.sqrt(np.clip(radius**2 - along**2, 0, None))
    u = unit(g - a)
    perp = np.c_[-u[:, 1], u[:, 0]]
    base = a + np.nan_to_num(along)[:, None] * u
    corners_ok = (radius < 2 * r_g) & (r_g > 0)
    for s in (1.0, -1.0):
        cands.append(base + s * np.nan_to_num(h)[:, None] * perp)
        valid.append(corners_ok)
    d = np.stack([np.where(v, np.linalg.norm(m - c, axis=1), np.inf) for c, v in zip(cands, valid)])
    best = np.argmin(d, axis=0)
    pts = np.stack(cands)[best, np.arange(len(m))]
    dist = d[best, np.arange(len(m))]
    dist = np.where(r_g > 0, dist, np.linalg.norm(m - a, axis=1))  # attacker on the goal centre: the lens is a point
    pts = np.where((r_g > 0)[:, None], pts, a)
    return dist, pts


def best_plans(danger: np.ndarray, other_cover: np.ndarray, stay_cover: np.ndarray, shift: np.ndarray, rho: float) -> dict:
    """AO5: uncovered danger for the actual, best single-change and best coordinated plans of one cross.

    danger (n_att,); other_cover (n_att,) attackers covered by defenders who stay anyway; stay_cover (n_def, n_att)
    whom each movable defender covers at his actual position; shift (n_def, n_att) shift needed from his momentum
    point to cover that attacker (inf if impossible). A defender either stays or moves to cover one reachable
    attacker he does not already cover. Ties: fewer moves, then smaller total shift.
    AO9: in the independent plan each defender takes his own best single change (others as played) and all act at once.
    Returns U_actual, U_single, U_coord, U_indep and the moves of each plan as (defender index, attacker index, shift).
    """
    n_def, n_att = stay_cover.shape
    options = [[None] + [j for j in range(n_att) if shift[i, j] <= rho and not stay_cover[i, j]] for i in range(n_def)]

    def uncovered(plan: tuple) -> float:
        cov = other_cover.copy()
        for i, j in enumerate(plan):
            if j is None:
                cov |= stay_cover[i]
            else:
                cov[j] = True
        return float(danger[~cov].sum())

    def key(plan: tuple) -> tuple:
        moves = [(i, j) for i, j in enumerate(plan) if j is not None]
        return (round(uncovered(plan), 12), len(moves), sum(shift[i, j] for i, j in moves))

    stay = tuple([None] * n_def)
    singles = [stay] + [tuple(j if k == i else None for k in range(n_def)) for i in range(n_def) for j in options[i][1:]]
    single = min(singles, key=key)
    n_combos = int(np.prod([len(o) for o in options])) if n_def else 1
    if n_combos > MAX_COMBOS:
        raise ValueError(f"{n_combos} plans to enumerate; raise MAX_COMBOS or prune")
    coord = min(itertools.product(*options), key=key) if n_def else stay
    own = []
    for i in range(n_def):  # each defender's own best single change, ties -> stay, then smaller shift
        best = min(options[i], key=lambda j: (round(uncovered(tuple(j if k == i else None for k in range(n_def))), 12),
                                              j is not None, 0.0 if j is None else shift[i, j]))
        own.append(best)
    indep = tuple(own)

    def moves(plan: tuple) -> list[tuple[int, int, float]]:
        return [(i, j, float(shift[i, j])) for i, j in enumerate(plan) if j is not None]

    return {
        "U_actual": uncovered(stay), "U_single": uncovered(single), "U_coord": uncovered(coord), "U_indep": uncovered(indep),
        "moves_single": moves(single), "moves_coord": moves(coord), "moves_indep": moves(indep), "n_combos": n_combos,
    }
