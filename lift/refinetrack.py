"""Second-pass tracking. Use a coarse motion gate only to disambiguate similar poles."""

from sleeve import detect
from motion import *
from concurrent.futures import ProcessPoolExecutor
from scipy.optimize import least_squares
from scipy.ndimage import median_filter
from scipy.signal import find_peaks
import time


def goodline(i):
    d = np.load(D / f"line{i:02d}.npz")
    t = d["t"]
    a = d["val"].copy()
    l, r, dt, n = load(N / "sets.json")[str(i)]
    use = (t >= l - 0.22) & (t <= r + 0.22)
    t = t[use]
    a = a[use]
    y = a[:, 0]
    m = a[:, 1]
    h = median_filter(y, 5)
    # Remove inconsistent high-frequency jumps on an otherwise rigid bar.
    pred = gf(h, 1.2)
    w = (abs(pred - y) < (8 if i <= 10 else 14)) & (abs(m - median_filter(m, 7)) < 0.033)
    y = np.interp(t, t[w], y[w])
    m = np.interp(t, t[w], m[w])
    a[:, 0] = gf(y, 0.67)
    a[:, 1] = gf(m, 1.1)
    return t, a, w


def first(i):
    l, r, dt, n = load(N / "sets.json")[str(i)]
    a, line, _ = goodline(i)
    b = np.load(D / f"tip{i:02d}.npz")
    t = b["t"]
    j = (t > l + dt - 0.25) & (t < r + dt + 0.25)
    t = t[j]
    ix = b["ix"][j]
    # Coarse positions estimated independently on the two views. Registrations
    # during a pan come from stationary background correspondences.
    p = b["val"][j]
    x, y = p[:, :2].T
    start = {
        1: 213,
        2: 150,
        3: 122,
        4: 166,
        5: 106,
        6: 131,
        7: 111,
        8: 116,
        9: 104,
        10: 123,
        11: 167,
        12: 163,
        13: 167,
        14: 145,
        15: 172,
    }
    x0 = np.full(len(t), start[i], float)
    if i == 2:
        h = xforms(i, 2, t)
        x0 = apply(h, np.stack([x0, np.full(len(t), 703.0)], 1)[:, None, :])[:, 0, 0]
    ok = (abs(x - x0) < (39 if i <= 10 else 24)) & (p[:, 3] > 0.37)
    Y = np.interp(t - dt, a, line[:, 0])
    for j in range(4):
        u = np.polyfit(Y[ok], y[ok], 1)
        y0 = np.polyval(u, Y)
        ok &= abs(y - y0) < 33
    # Reject a wrong slope solution, not poor data coverage.
    if i == 14 or (i >= 11 and not 0.35 < u[0] < 0.69):
        y0 = 0.544 * Y + 193 if i in (12, 14) else 0.48 * Y + 240
    return t, ix, np.stack([x0, y0], 1)


def one(i):
    out = D / f"cap{i:02d}.npz"
    if out.exists():
        return
    begin = time.time()
    b = Video(i, 2)
    t, ix, est = first(i)
    vals = []
    for f, guess in zip(ix, est):
        vals.append(detect(b.get(f, 1), i >= 11, center=guess))
    q = np.array(vals)
    d = q[:, :2] - est
    print(
        i,
        "res",
        np.percentile(abs(d), [50, 95, 99], axis=0).round(2).tolist(),
        "jumps",
        np.sum(norm(np.diff(q[:, :2], axis=0)) > 25),
        "sec",
        round(time.time() - begin, 1),
        flush=True,
    )
    np.savez(out, t=t, val=q, prior=est, ix=ix)
    b.close()


def clean_cap(i):
    data = np.load(D / f"cap{i:02d}.npz")
    t = data["t"]
    q = data["val"].copy()
    diff = q[:, :2] - data["prior"]
    b = median_filter(q[:, :2], (5, 1))
    good = (norm(q[:, :2] - b) < 10) & (abs(diff[:, 0]) < 38) & (abs(diff[:, 1]) < 38) & (q[:, 3] > 0.20)
    for j in range(2):
        approx = gf(interp(t[good], q[good, :2], t), 1.5, axis=0)
        good &= norm(approx - q[:, :2]) < 8
    q[:, :2] = gf(interp(t[good], q[good, :2], t), 0.8, axis=0)
    q[:, 2] = gf(median_filter(interp(t[good], q[good, 2], t), 3), 1.1)
    return t, q, good


def sync_est(i):
    a, x, valid = goodline(i)
    b, p, ok = clean_cap(i)
    p[:, :2] = rectify(i, 2, b, p[:, None, :2])[:, 0]
    l, r, dt, n = load(N / "sets.json")[str(i)]
    x0 = gf(x[:, 0], 1.6)

    def fit(d, t=a, source=x0):
        yy = np.interp(t + d, b, p[:, 1])
        xx = source
        filt = np.interp(t + d, b, ok) > 0.7
        filt &= np.isfinite(xx) & (t + d >= b[0]) & (t + d <= b[-1])
        if filt.sum() < 15:
            return [0, 0, 0], 1e6
        u, v = xx[filt], yy[filt]
        # Compare the same ascent and descent with a nonlinear perspective correction.
        M = np.array([np.ones_like(u), u - u.mean(), 0.005 * (u - u.mean()) ** 2]).T
        w = np.ones(len(u))
        for _ in range(3):
            c = np.linalg.lstsq(M * w[:, None], v * w, rcond=None)[0]
            e = M @ c - v
            w = 1.0 / np.sqrt(1 + (e / 6.0) ** 2)
        return np.percentile(abs(e), [25, 50, 90]), np.mean(np.log1p((e / 6.0) ** 2))

    grid = dt + np.arange(-0.145, 0.146, 0.003)
    obj = np.array([fit(d)[1] for d in grid])
    best = grid[np.argmin(obj)]
    y = np.interp(a + best, b, p[:, 1])
    minima = find_peaks(x0, distance=54, prominence=(85 if i < 11 else 145))[0]
    ma = find_peaks(gf(y, 2), distance=54, prominence=74)[0]
    offsets = []
    for f in minima:
        sel = np.where(abs(a - a[f]) <= 1.26)[0]
        z = best + np.arange(-0.1, 0.11, 0.008)
        k = np.argmin([fit(d, a[sel], x0[sel])[1] for d in z])
        offsets.append(z[k] - best)
    shifts = [min(abs(a[ma] - a[i])) for i in minima] if len(ma) else [999]
    print(
        i,
        f"{dt:.3f} {best:.3f}",
        "peaks",
        len(minima),
        len(ma),
        "ok%",
        round(100 * ok.mean()),
        "offset P90 (ms)",
        round(np.percentile(np.abs(offsets), 90) * 1e3),
        "fit(px)",
        fit(best)[0].round(1),
        "max dt",
        np.max(shifts).round(2),
        flush=True,
    )
    return dict(
        dt=float(best),
        timing_variations=offsets,
        pk1=a[minima],
        pk2=a[ma] + best,
        passrate=ok.mean(),
        fit=fit(best)[0],
    )


if __name__ == "__main__":
    order = [3, 11, 1, 2, 5, 14, 4, 8, 6, 12, 9, 7, 13, 10, 15]
    with ProcessPoolExecutor(3) as pool:
        list(pool.map(one, order))
    res = {str(i): sync_est(i) for i in range(1, 16)}
    dump(D / "syncVisual.json", res)
