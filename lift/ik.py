"""Anthropometry-constrained multi-view inverse kinematics for RDL and squat.
Coordinates in metres. +X is the lifter's left, +Y up, +Z towards the front of the platform.
"""

from person import *
from scipy.linalg import solveh_banded
from scipy.ndimage import gaussian_filter1d as gf, median_filter
import time


def smoothstep(x, scale=0.05):
    return np.clip(x / scale, 0.0, 1.0)


def dot(u, v):
    return (u * v).sum(-1)


def angle(a, b, c):
    return np.degrees(np.arccos(np.clip(dot(unit(a - b), unit(c - b)), -1, 1)))


def reproj(camera, x):
    q = pj(camera, x)
    J = np.stack([(pj(camera, x + u * 0.00001) - q) * 1e5 for u in np.eye(3)], axis=-1)
    return q, J


def band(H, b, x, v, a):
    # Independent 3D blocks per frame, with velocity and acceleration priors.
    n, k = b.shape
    diag = np.zeros((2 * k + 1, n * k))
    for j in range(k):
        diag[j].reshape(n, k)[:, : k - j] = np.diagonal(H, offset=j, axis1=1, axis2=2)
    for w, coefs in [(v, [1, -1]), (a, [1, -2, 1])]:
        sigma = 1.0 / np.repeat(w, 3) ** 2
        total = n + 1 - len(coefs)
        d = sum(c * x[j : j + total] for j, c in enumerate(coefs)) * sigma
        for j, c in enumerate(coefs):
            b[j : j + total] -= c * d
            for m in range(j, len(coefs)):
                diag[(m - j) * k].reshape(n, k)[j : j + total] += c * coefs[m] * sigma
    return solveh_banded(
        diag, b.ravel(), lower=True, overwrite_ab=True, overwrite_b=True, check_finite=False
    )


class Block:
    def __init__(self, x):
        self.x = x
        n, m = x.shape[:2]
        self.h = np.zeros((n, 3 * m, 3 * m))
        self.b = np.zeros((n, 3 * m))
        self.idx = [slice(3 * j, 3 * j + 3) for j in range(m)]

    def vector(self, terms, target, sigma, wt=1.0):
        residual = target - sum(c * self.x[:, j] for j, c in terms)
        w = np.broadcast_to((np.asarray(wt) / np.asarray(sigma)) ** 2, residual.shape)
        for j, a in terms:
            self.b[:, self.idx[j]] += a * residual * w
            for k, b in terms:
                self.h[:, self.idx[j], self.idx[k]] += a * b * w[:, :, None] * np.eye(3)

    def length(self, terms, length, sigma, base=0.0):
        delta = sum(c * self.x[:, j] for j, c in terms) - base
        u = unit(delta)
        w = 1.0 / np.asarray(sigma) ** 2
        vec = (length - norm(delta)) * w
        dens = u[:, :, None] * u[:, None, :] * np.asarray(w)[..., None, None]
        for j, a in terms:
            self.b[:, self.idx[j]] += a * vec[:, None] * u
            for k, b in terms:
                self.h[:, self.idx[j], self.idx[k]] += a * b * dens

    def image(self, cam, index, obs, weights, tau, proxy=None, der=1.0):
        xyz = self.x[:, index] if proxy is None else proxy
        pred, J = reproj(cam, xyz)
        J = J * der
        residual = obs - pred
        wt = (weights**2) / (1.0 + (norm(residual) / tau) ** 2)
        G = J.transpose(0, 1, 3, 2) * wt[:, :, None, None]
        dens = G @ J
        rhs = (G @ residual[:, :, :, None])[..., 0]
        for n, j in enumerate(index):
            self.h[:, self.idx[j], self.idx[j]] += dens[:, n]
            self.b[:, self.idx[j]] += rhs[:, n]

    def centerline(self, cam, left, right, obs, weight, sigma):
        pair = self.x[:, [left, right]]
        pred, jac = reproj(cam, pair)
        error = (obs[:, :, 0] - pred[:, :, 0]).mean(1)
        w = (weight / sigma) ** 2 / (1 + (error / 22) ** 2)
        for i, ja in enumerate((left, right)):
            D = jac[:, i, 0, :] * 0.5
            self.b[:, self.idx[ja]] += D * (error * w)[:, None]
            for k, jb in enumerate((left, right)):
                self.h[:, self.idx[ja], self.idx[jb]] += (
                    D[:, :, None] * jac[:, k, 0, None, :] * (0.5 * w[:, None, None])
                )

    def solve(self, v, a):
        return band(
            self.h, self.b, self.x.reshape(len(self.x), -1), np.asarray(v), np.asarray(a)
        ).reshape(self.x.shape)


def footpad(i, X, basepos):
    feet = X[:, 15:17, :]
    # Fixed feet are a weak observation. Local ankle pose is still allowed to move.
    p = np.median(feet, axis=0)
    p[:, 1] = np.clip(p[:, 1], 0.087, 0.111)
    return 0.55 * p + 0.45 * np.asarray(basepos)


def solver(i, t, s, cams, params, twice=True, delay=0.0, variant=0, iterations=10, arm=0.0, anchor=0.0):
    x, e, q, r = raw(i, cams, t, twice, delay)
    a, b = camera_pair(i, cams)
    n = len(t)
    sq = i > 10
    subj = params["people"][ident(i)]
    pars = params["sets"][str(i)]
    H = np.array(pars["grip"])
    grip = barpoints(s, H)
    sw, pw, trunk, up, low, fem, tib = subj["lengths"]
    reach = up + low - (0.014 if variant >= 3 else 0.008) + arm
    up = reach * 0.474
    low = reach - up
    hand = 0.062 if sq else 0.068
    if ident(i) == "c":
        hand += 0.005
    feet = footpad(i, x, pars["foot"])
    ids = [5, 6, 7, 8, 11, 12, 13, 14, 15, 16]
    u = x[:, ids, :].copy()
    u = gf(median_filter(u, (5, 1, 1)), 1.6, axis=0)
    u[:, :, 1] = np.clip(u[:, :, 1], 0.06, 2.0)
    u[:, :, 0] = np.clip(u[:, :, 0], -0.67, 0.67)
    u[:, :, 2] = np.clip(u[:, :, 2], (0.78 if sq else -0.08), (2.1 if sq else 1.36))
    u[:, 8:10, :] = feet
    raw0 = u.copy()
    # Forearms point toward a single pair of constant bar contacts.
    ext = grip - u[:, :2]
    if not sq:
        u[:, 2:4] = 0.35 * u[:, 2:4] + 0.65 * (u[:, :2] + 0.47 * ext)
    # Contact-prior direction for the bar at the upper back is determined
    # by the fitted thorax direction, with no measured spine-curvature claim.
    lowpos = smoothstep((np.percentile(s[:, 1], 89) - s[:, 1]) - 0.030, 0.52)
    lateral = np.array([sw, 0.0, 0.0])
    vobs = []
    for view, (cam, P) in enumerate([(a, q), (b, r)]):
        columns = ids + [9, 10]
        heat = P[:, columns, 2]
        valid = np.clip((heat - 1.0) / 3.3, 0.08, 1.0)
        valid[P[:, columns, 1] > 1256] *= 0.26
        if sq and view == 0:
            valid[:, 8:10] *= 0.75
        if view == 1:
            valid[:, 1::2] *= 0.76
            valid[:, 3] *= 0.65
            valid[:, 11] *= 0.65
        if anchor:
            # Sensitivity to the choice of pelvis and shoulder centre in the two views.
            # Weighting is squared later. Refit once in each direction.
            valid[:, [0, 1, 4, 5]] *= float(1.75 ** (anchor if view == 1 else -anchor))
        W = np.array(
            [0.023, 0.023, 0.017, 0.017, 0.021, 0.021, 0.015, 0.015, 0.016, 0.016, 0.015, 0.015]
        )
        if variant == 1:
            valid[:] = 1.0
            W[:] = 0.019
        if variant >= 3:
            W[[2, 3]] *= 0.74
            W[[6, 7]] *= 0.8
            valid[:, [2, 3, 6, 7]] *= 1.09
        if variant == 2:
            valid[:, [0, 1, 4, 5]] *= 0.89
        scale = np.maximum(0.65, cam[0] / np.maximum((raw0 - cam[4:7]) @ axes(cam)[2], 0.25) / 300)
        scale = np.concatenate([scale, scale[:, 2:4]], 1)
        detected = P[:, columns, :2].copy()
        if variant >= 6 and sq:
            # Elbow centres are reasonably visible even while both shoulders are hidden by the bar.
            valid[:, 2:4] *= 1.68
            valid[:, 10:] *= 1.13
        if variant >= 5:
            lookup = np.load(D / f"offset{i:02d}.npz")["data"][view]
            top, bottom = np.percentile(s[:, 1], [90, 5])
            offsets = interp(
                np.linspace(0.0, 1.0, 11), lookup, np.clip((top - s[:, 1]) / (top - bottom), 0, 1)
            )
            select = [0, 1, 4, 5]
            detected[:, select, 1] -= offsets * scale[:, select] * 300
        vobs.append((cam, detected, valid / (W[None, :] * 300 * scale), scale))
    for it in range(iterations):
        block = Block(u)
        for camera, obs, wt, scale in vobs:
            tau = np.maximum(15, scale * (38 if it < 2 else 21))
            block.image(camera, range(10), obs[:, :10], wt[:, :10], tau[:, :10])
            wrist = grip + (u[:, 2:4] - grip) * (hand / low)
            block.image(camera, [2, 3], obs[:, 10:], wt[:, 10:], tau[:, 10:], wrist, hand / low)
        if variant >= 4:
            conf = np.clip((q[:, 11:13, 2].mean(1) - 2) / 2.4, 0.15, 1)
            block.centerline(a, 4, 5, q[:, 11:13], conf, 4.5 if sq else 2.8)
            block.centerline(
                a,
                0,
                1,
                q[:, 5:7],
                np.clip((q[:, 5:7, 2].mean(1) - 2) / 2.5, 0.24, 1),
                5.5 if sq else 3.4,
            )
        stiff = 0.010 if it == 0 else 0.005 if it < 3 else 0.0034
        for j, h in enumerate([1, -1]):
            block.vector(
                [(8 + j, 1.0)], feet[j], [0.0045, 0.0055, 0.0055] if not sq else [0.008, 0.006, 0.008]
            )
            block.length([(6 + j, 1), (8 + j, -1)], tib, stiff)
            block.length([(4 + j, 1), (6 + j, -1)], fem, stiff * 1.18)
            block.length([(j, 1), (2 + j, -1)], up, stiff * 1.35)
            block.length([(2 + j, 1)], low, stiff * 1.21, grip[:, j])
            block.length([(j, 1), (4 + j, -1)], trunk - 0.018 * lowpos, 0.023)
            if not sq:
                block.length(
                    [(j, 1)],
                    reach - 0.006,
                    0.012 if variant >= 3 else 0.009 if variant != 2 else 0.006,
                    grip[:, j],
                )
                # Limit elbow reversal with a weak near-extended elbow prior.
                block.vector(
                    [(2 + j, 1), (j, -low / reach)],
                    grip[:, j] * (up / reach) + [h * 0.022, 0.0, -0.009],
                    [0.024, 0.023, 0.030] if variant >= 3 else [0.019, 0.018, 0.024],
                )
            else:
                block.vector(
                    [(2 + j, 1), (j, -1)], np.array([h * 0.123, -0.158, -0.134]), [0.055, 0.097, 0.075]
                )
        block.length([(0, 1), (1, -1)], sw, 0.008)
        block.length([(4, 1), (5, -1)], pw, 0.009)
        hipmid = (u[:, 4] + u[:, 5]) * 0.5
        should = (u[:, 0] + u[:, 1]) * 0.5
        U = unit(should - hipmid)
        lat = unit(u[:, 0] - u[:, 1])
        fw = unit(np.cross(lat, U))
        # Thorax can turn and tilt, pelvis can move. The soft bilateral priors
        # express body proportions and do not pin the two knees to one trajectory.
        block.vector([(0, 1), (1, -1)], lateral, [0.05, 0.031, 0.048])
        block.vector([(4, 1), (5, -1)], [pw, 0.0, 0.0], [0.044, 0.022, 0.037])
        block.vector([(0, 1), (1, -1), (4, -sw / pw), (5, sw / pw)], np.zeros(3), [0.07, 0.046, 0.055])
        block.length(
            [(0, 0.5), (1, 0.5), (4, -0.5), (5, -0.5)], trunk - (0.029 if sq else 0.011) * lowpos, 0.017
        )
        if sq:
            block.vector([(0, 0.5), (1, 0.5)], s[:, :3] - 0.063 * U + 0.029 * fw, [0.035, 0.026, 0.054])
            block.vector([(0, 1), (1, -1)], axisbar(s) * sw, [0.1, 0.022, 0.052])
        else:
            # Keep the bar forward of the shin; a soft bound only when the bar is below the knee.
            for j in (0, 1):
                k = u[:, j + 6]
                ank = u[:, j + 8]
                h = np.clip((s[:, 1] - ank[:, 1]) / np.maximum(0.18, k[:, 1] - ank[:, 1]), 0.0, 1.0)
                bound = s[:, 2] + s[:, 4] * (k[:, 0] - s[:, 0]) - 0.042
                d = bound - ((1 - h) * ank[:, 2] + h * k[:, 2])
                active = (s[:, 1] < k[:, 1] + 0.065) & (d < 0)
                block.vector(
                    [(6 + j, 1)],
                    np.column_stack([k[:, 0], k[:, 1], k[:, 2] + np.minimum(d, 0)]),
                    [1e4, 1e4, 0.010],
                    active[:, None].astype(float),
                )
        # Damping and weak depth fallback in a prolonged occlusion.
        for j in range(10):
            block.vector([(j, 1)], raw0[:, j], 0.17)
        vel = [0.053] * 2 + [0.056] * 2 + [0.042] * 2 + [0.04] * 2 + [0.011] * 2
        acc = [0.0035] * 2 + [0.0038] * 2 + [0.0037] * 2 + [0.0038] * 2 + [0.0019] * 2
        if variant == 1:
            acc = [0.007] * 10
        if variant == 2:
            acc = [0.00265] * 8 + [0.0013] * 2
        du = block.solve(vel, acc)
        u += np.clip(du, -0.10, 0.10) * (0.70 if it < 4 else 0.88)
    # Head is fitted from both ears and the near shoulder; a forward-looking
    # direction is estimated from nose and eye landmarks, never facial identity.
    ears = x[:, 3:5].mean(1)
    nose = x[:, 0]
    base = should + 0.192 * U + 0.043 * fw
    if ident(i) == "c":
        base += 0.021 * U
    direction = unit(gf(nose - ears, 3.0, axis=0))
    head = base + 0.65 * np.clip(ears - base, -0.103, 0.103) + 0.016 * fw
    head = gf(median_filter(head, (3, 1)), 1.65, axis=0)
    wrist = grip + unit(u[:, 2:4] - grip) * hand
    X = np.concatenate([u[:, :4], wrist, u[:, 4:], grip, head[:, None, :]], axis=1)
    return X, direction, np.stack([q, r]), x, e


def build(
    i, variant=0, twice=True, cams=None, delta=0.0, arm=0.0, p=None, anchor=0.0, baseline_grid=False
):
    if cams is None:
        cams = bundlecams()
    if p is None:
        p = load(D / "lengths.json")
    # The first two baselines were tested on a uniform clock. Other methods
    # and the released fit all use actual rear-camera frame times.
    t = lin(i) if baseline_grid else nativegrid(i)[0]
    s, res, z = solve(i, t, delta, cams, twice=twice)
    X, head, obs, rawx, err = solver(i, t, s, cams, p, twice, delta, variant, arm=arm, anchor=anchor)
    return dict(
        i=i, s=s, t=t, X=X, head=head, obs=obs, tri=rawx, mismatch=err, barres=res, precision=getw(z)
    )


def one(i):
    t0 = time.time()
    m = build(i, twice=False, baseline_grid=True)
    np.savez(D / f"trial{i:02d}.npz", **m)
    X = m["X"]
    stats = []
    for u, v in [(0, 2), (2, 12), (6, 8), (8, 10), (0, 6)]:
        lengths = norm(X[:, u : u + 2] - X[:, v : v + 2])
        stats.append([int(np.median(lengths) * 1000), round(float(np.std(lengths) * 1000), 1)])
    a = angle(X[:, 6:8], X[:, 8:10], X[:, 10:12])
    print(
        i,
        stats,
        np.percentile(180 - a, [5, 95], axis=0).round().astype(int).ravel(),
        round(time.time() - t0, 1),
        flush=True,
    )


if __name__ == "__main__":
    order = list(map(int, sys.argv[1:])) or [3, 11, 14, 6, 1, 2, 4, 5, 7, 8, 9, 10, 12, 13, 15]
    with ProcessPoolExecutor(2) as pool:
        list(pool.map(one, order))
