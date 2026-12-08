"""Small penalised logistic regression and scoring helpers (numpy + scipy only)."""
import numpy as np
from scipy.optimize import minimize


def fit_logistic(X: np.ndarray, y: np.ndarray, l2: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """L2-penalised logistic regression on standardised X (intercept unpenalised). Returns (coef, mean, std)."""
    mu, sd = X.mean(0), X.std(0) + 1e-9
    Z = np.c_[np.ones(len(X)), (X - mu) / sd]

    def loss(w):
        z = Z @ w
        nll = np.sum(np.logaddexp(0, z) - y * z)
        return nll + l2 * np.sum(w[1:] ** 2), Z.T @ (1 / (1 + np.exp(-z)) - y) + 2 * l2 * np.r_[0, w[1:]]

    w = minimize(loss, np.zeros(Z.shape[1]), jac=True, method="L-BFGS-B").x
    return w, mu, sd


def predict_logistic(model: tuple[np.ndarray, np.ndarray, np.ndarray], X: np.ndarray) -> np.ndarray:
    w, mu, sd = model
    return 1 / (1 + np.exp(-(np.c_[np.ones(len(X)), (X - mu) / sd] @ w)))


def log_loss(y: np.ndarray, p: np.ndarray) -> float:
    return float(np.mean(log_loss_each(y, p)))


def log_loss_each(y: np.ndarray, p: np.ndarray) -> np.ndarray:
    """Per-observation log loss."""
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return -(y * np.log(p) + (1 - y) * np.log(1 - p))


def auc(y: np.ndarray, p: np.ndarray) -> float:
    """Rank-based AUC (Mann-Whitney)."""
    order = np.argsort(p)
    ranks = np.empty(len(p))
    ranks[order] = np.arange(1, len(p) + 1)
    n1 = y.sum()
    return float((ranks[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * (len(y) - n1)))


def lomo_predict(X: np.ndarray, y: np.ndarray, groups: np.ndarray, l2: float) -> np.ndarray:
    """Held-out probabilities, leaving one group (match) out at a time."""
    p = np.empty(len(y))
    for g in np.unique(groups):
        test = groups == g
        p[test] = predict_logistic(fit_logistic(X[~test], y[~test], l2), X[test])
    return p


def match_bootstrap(values: np.ndarray, groups: np.ndarray, stat, n: int = 2000, seed: int = 0) -> np.ndarray:
    """Bootstrap a statistic by resampling groups (matches) with replacement.

    `stat(idx)` receives row indices of the resample and returns a float.
    """
    rng = np.random.default_rng(seed)
    uniq = np.unique(groups)
    rows = {g: np.flatnonzero(groups == g) for g in uniq}
    out = np.empty(n)
    for b in range(n):
        idx = np.concatenate([rows[g] for g in rng.choice(uniq, len(uniq), replace=True)])
        out[b] = stat(idx)
    return out
