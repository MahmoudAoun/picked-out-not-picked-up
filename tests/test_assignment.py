import numpy as np

from src.features.assignment import best_plans, lens_nearest
from src.models.arrival import lomo_displacement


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


def test_plans_single_vs_coordinated():
    # Two attackers (danger 0.5, 0.3), nobody covered. Defender 0 can reach only attacker 0; defender 1 both.
    danger = np.array([0.5, 0.3])
    other = np.array([False, False])
    stay = np.zeros((2, 2), dtype=bool)
    shift = np.array([[1.0, np.inf], [0.5, 1.5]])
    out = best_plans(danger, other, stay, shift, rho=2.0)
    assert out["U_actual"] == 0.8 and np.isclose(out["U_single"], 0.3) and out["U_coord"] == 0
    assert out["moves_single"] == [(1, 0, 0.5)]  # tie on danger -> smaller shift
    assert sorted(m[:2] for m in out["moves_coord"]) == [(0, 0), (1, 1)]


def test_moving_a_defender_uncovers_his_man():
    # Defender 0 covers attacker 1 (danger 0.1); attacker 0 (0.4) is free and only defender 0 can reach him.
    out = best_plans(np.array([0.4, 0.1]), np.array([False, False]), np.array([[False, True]]),
                     np.array([[1.0, 0.0]]), rho=2.0)
    assert np.isclose(out["U_actual"], 0.4) and np.isclose(out["U_single"], 0.1)


def test_lomo_displacement_recovers_linear_rule():
    rng = np.random.default_rng(1)
    F = np.c_[np.ones(200), rng.normal(size=(200, 2))]
    Y = F @ np.array([[0.5, 0.0], [1.2, 0.0], [0.0, 1.2]])
    pred = lomo_displacement(F, Y, np.repeat(np.arange(10), 20))
    assert np.allclose(pred, Y)


def test_independent_moves_can_collide():
    # Attacker 0 (0.5) is free; attackers 1 and 2 (0.2 each) are covered by defenders 0 and 1, who can both reach
    # attacker 0. Alone, each defender's best move is to switch to attacker 0 (gain 0.3); together they both go and
    # leave attackers 1 and 2: worse than one of them going alone.
    stay = np.array([[False, True, False], [False, False, True]])
    shift = np.array([[1.0, 0.0, np.inf], [1.0, np.inf, 0.0]])
    out = best_plans(np.array([0.5, 0.2, 0.2]), np.zeros(3, bool), stay, shift, rho=2.0)
    assert np.isclose(out["U_actual"], 0.5) and np.isclose(out["U_single"], 0.2) and np.isclose(out["U_coord"], 0.2)
    assert np.isclose(out["U_indep"], 0.4) and len(out["moves_indep"]) == 2
