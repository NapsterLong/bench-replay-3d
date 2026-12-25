"""Schur complement bundle adjustment: static room + sampled rigid-bar sweeps.
Hold out alternate time windows to avoid using every sample for calibration.
"""

from rigid import *
from scipy.optimize._numdiff import approx_derivative


def topo(s):
    cams = unpack(s)[0]
    cams["lengths"] = s[63:68]
    return cams


fixed = np.array([0.65, 0.676, 0.716, 0.745, 0.20])


def prior(j, q):
    v = residuals(j, q[:63])
    return np.concatenate(
        [
            v,
            (q[63:] - fixed) / [0.009, 0.011, 0.018, 0.016, 0.006],
            [(q[45] - 1.10) / 0.025, (q[46] - 1.20) / 0.028],
            (q[4:7] - q[13:16]) / [0.045, 0.025, 0.08],
            (q[22:25] - q[31:34]) / [0.085, 0.035, 0.085],
        ]
    )


def basis(k):
    base = camnames.index(k) * 9
    return np.arange(base, base + 9)


def jac(function, x, ids):
    return np.stack(
        [(function(x + np.eye(len(x))[k] * 0.00001) - function(x)) / 0.00001 for k in ids], axis=-1
    )


def huber(r, k):
    return (1 + (r / k) ** 2) ** (-0.25)


def run():
    sc = load(N / "scene.json")
    if sc["A"]["z"][-1][0] == 27:
        sc["A"]["z"].pop()
    q = np.r_[load(D / "initial_calib.json"), fixed]
    source = q.copy()
    groups = []
    for i in range(1, 16):
        m = measure(i, twice=False)
        A = np.arange(9, len(m["t"]) - 5, 23)
        samples = subsample(m, A)
        weights = getw(samples)
        weights[:, 10] = 1 / 0.026
        weights[:, 11] = 1 / 0.047
        # Don't let wrist bias force the metric calibration
        weights[:, 8] *= 0.4
        mask = np.arange(len(A)) % 4 != 3
        weights[~mask] = 0.0
        start = seed(i, m)[0][A]
        groups.append([samples, weights, start, mask])
    for iteration in range(14):
        r = prior(sc, q)
        dr = approx_derivative(lambda p: prior(sc, p), q, method="2-point", abs_step=1e-5)
        w = huber(r, 1.7)
        H = (dr * w[:, None]).T @ (dr * w[:, None])
        g = dr.T @ (r * w * w)
        update = []
        loss = 0.0
        for m, base, s, mask in groups:
            qi = np.r_[basis(m["a"]), basis(m["b"]), np.arange(63, 68)]
            cams = topo(q)
            r = raw_res(s, m, cams)
            J = np.stack(
                [(raw_res(s + np.eye(5)[k] * 0.00001, m, cams) - r) * 1e5 for k in range(5)], -1
            )
            K = np.stack(
                [(raw_res(s, m, topo(q + np.eye(len(q))[k] * 0.00001)) - r) * 1e5 for k in qi], -1
            )
            wt = (
                base
                * huber(r * base, 3.1 if iteration < 3 else 1.8)
                / np.sqrt(max(6, mask.sum() * 0.23))
            )
            J *= wt[:, :, None]
            K *= wt[:, :, None]
            r *= wt
            loss += np.sum(r * r)
            A = J.transpose(0, 2, 1)
            U = K.transpose(0, 2, 1)
            block = A @ J + np.eye(5) * 0.01
            reg = A @ K
            rhs = A @ r[..., None]
            solved = np.linalg.solve(block, np.concatenate([reg, rhs], -1))
            grad = U @ (r[..., None] - J @ solved[:, :, -1:])
            hess = U @ (K - J @ solved[:, :, :-1])
            g[qi] += grad.sum(0)[:, 0]
            H[np.ix_(qi, qi)] += hess.sum(0)
            update.append((qi, solved))
        step = -np.linalg.solve(H + np.eye(len(q)) * 1.0e-7, g)
        alpha = 0.70 if iteration < 4 else 0.98
        for data, (qi, X) in zip(groups, update):
            data[2] -= alpha * ((X[:, :, :-1] @ step[qi]) + X[:, :, -1])
        q += alpha * step
        print(
            iteration,
            round(float(loss), 2),
            "stat",
            round(float(np.mean(abs(prior(sc, q)))), 3),
            "f",
            q[::9][:5].round(1),
            q[45:48].round(4),
            q[63:].round(4),
            flush=True,
        )
    print("result")
    residuals(sc, q, True)
    dump(D / "bundle.json", q)


if __name__ == "__main__":
    run()
