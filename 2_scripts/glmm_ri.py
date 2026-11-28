"""Random-intercept logistic regression by adaptive-free Gauss-Hermite quadrature (maximum likelihood).
fit(y, X, g) -> dict(beta, se_beta, sigma, sigma_ci, mor, mor_ci, converged). X must include an intercept column.
Median odds ratio MOR = exp(sqrt(2*sigma^2) * 0.6745) (Merlo 2006). CI from the profile-free Wald interval on log(sigma)."""
import numpy as np
from scipy import optimize, special

def _nll(theta, y, X, gi, ng, nodes, w):
    k = X.shape[1]; beta = theta[:k]; s = np.exp(theta[k])
    eta = X @ beta
    # (n_obs, n_nodes) linear predictor at each quadrature node
    lin = eta[:, None] + np.sqrt(2.0) * s * nodes[None, :]
    ll_obs = y[:, None] * lin - np.logaddexp(0, lin)
    ll_grp = np.zeros((ng, len(nodes)))
    np.add.at(ll_grp, gi, ll_obs)
    m = ll_grp.max(axis=1, keepdims=True)
    return -np.sum(m[:, 0] + np.log(np.exp(ll_grp - m) @ w / np.sqrt(np.pi)))

def _hess(f, x, h=1e-4):
    n = len(x); H = np.zeros((n, n))
    for i in range(n):
        for j in range(i, n):
            e_i = np.zeros(n); e_j = np.zeros(n); e_i[i] = h; e_j[j] = h
            H[i, j] = H[j, i] = (f(x + e_i + e_j) - f(x + e_i - e_j) - f(x - e_i + e_j) + f(x - e_i - e_j)) / (4 * h * h)
    return H

def fit(y, X, g, n_nodes=30):
    y = np.asarray(y, float); X = np.asarray(X, float)
    _, gi = np.unique(np.asarray(g), return_inverse=True); ng = gi.max() + 1
    nodes, w = special.roots_hermite(n_nodes)
    f = lambda t: _nll(t, y, X, gi, ng, nodes, w)
    t0 = np.zeros(X.shape[1] + 1); t0[-1] = np.log(0.5)
    r = optimize.minimize(f, t0, method="BFGS", options={"gtol": 1e-6, "maxiter": 2000})
    H = _hess(f, r.x); cov = np.linalg.inv(H); se = np.sqrt(np.clip(np.diag(cov), 0, None))
    k = X.shape[1]; ls, lse = r.x[k], se[k]
    sig = np.exp(ls); sci = np.exp([ls - 1.96 * lse, ls + 1.96 * lse])
    mor = lambda s: float(np.exp(np.sqrt(2 * s * s) * 0.6745))
    return {"beta": r.x[:k], "se_beta": se[:k], "sigma": float(sig), "sigma_ci": [float(sci[0]), float(sci[1])],
            "mor": mor(sig), "mor_ci": [mor(sci[0]), mor(sci[1])], "converged": bool(r.success) or r.status == 2, "nll": float(r.fun)}

if __name__ == "__main__":
    # Validation on simulated data only (no study data): 33 hospitals, about 50 patients each, true sigma 0.5, MOR 1.61
    rng = np.random.RandomState(1)
    res = []
    for rep in range(20):
        G = 33; n = rng.poisson(50, G) + 10; g = np.repeat(np.arange(G), n); b = rng.normal(0, 0.5, G)
        x = rng.normal(size=len(g)); eta = -0.3 + 0.8 * x + b[g]; y = rng.binomial(1, 1 / (1 + np.exp(-eta)))
        f_ = fit(y, np.column_stack([np.ones(len(g)), x]), g)
        res.append((f_["sigma"], f_["beta"][1], f_["sigma_ci"][0] <= 0.5 <= f_["sigma_ci"][1]))
    a = np.array(res)
    print("true sigma 0.5 | mean estimate %.3f | true slope 0.8 | mean estimate %.3f | CI coverage of sigma %d/20" % (a[:, 0].mean(), a[:, 1].mean(), a[:, 2].sum()))
