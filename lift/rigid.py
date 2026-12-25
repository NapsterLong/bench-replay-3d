"""Fused rigid bar fit, using signed image line, collars, bore and rear hub measures."""

from base import *
from motion import camkey, rectify, forward
from cameras import *
from refinetrack import goodline, clean_cap
from scipy.ndimage import median_filter, gaussian_filter1d as gf
from scipy import sparse
from scipy.sparse.linalg import spsolve
from functools import lru_cache
from concurrent.futures import ProcessPoolExecutor


@lru_cache(1)
def scene():
    src = D / "calib.json"
    u = np.array(load(src if src.exists() else D / "initial_calib.json"))
    cams = unpack(u)[0]
    if len(u) > 63:
        cams["lengths"] = u[63:68]
    return cams


def lin(i):
    a, b, dt, n = load(N / "sets.json")[str(i)]
    return np.arange(int(round((b - a) * 30)) + 1) / 30 + a


def nativegrid(i):
    # Use unique consecutive rear frames as the true timeline. The 60 Hz front
    # stream is sampled at the nearest actual timestamp, not at every other packet.
    base = lin(i)
    src = np.load(D / f"{key(i, 2)}-index.npz")["t"]
    n = len(base)
    gaps = abs((src[: len(src) - n + 1] + src[n - 1 :] - base[0] - base[-1]) * 0.5 - shift(i))
    idx = np.argmin(gaps) + np.arange(n)
    return src[idx] - shift(i), idx


def shift(i):
    return load(D / "syncVisual.json")[str(i)]["dt"]


def poses(i, v, t, jitter=0.0, twice=True):
    k = key(i, v)
    obs = []
    for rep in range(2 if twice else 1):
        f = D / f"pose{rep}-{k}.npz"
        if not f.exists():
            if rep > 0:
                break
            f = D / f"coarse{k}.npz"
        q = np.load(f)
        p = q["p"]
        u = q["t"]
        # remove rare frame-scale peak swaps before aligning sample times
        K = median_filter(p[:, :, :2], (3, 1, 1))
        jac = norm(p[:, :, :2] - K)
        p[:, :, 2] *= np.clip(25 / (jac + 0.01), 0.04, 1)
        p[:, :, :2] = np.where(jac[:, :, None] > 44, K, p[:, :, :2])
        xy = rectify(i, v, u, p[:, :, :2])
        p[:, :, :2] = xy
        obs.append(interp(u, p, t))
    p = obs[0]
    if len(obs) > 1:
        q = obs[1]
        dis = norm(p[:, :, :2] - q[:, :, :2])
        w = (q[:, :, 2] + 0.5) ** 2 / ((q[:, :, 2] + 0.5) ** 2 + (p[:, :, 2] + 0.5) ** 2)
        p[:, :, :2] += (q[:, :, :2] - p[:, :, :2]) * (w * 0.82)[:, :, None]
        p[:, :, 2] = np.sqrt((p[:, :, 2] ** 2 + q[:, :, 2] ** 2) * 0.5) * np.clip(
            (0.15 + dis / 25) ** (-0.52), 0.18, 1.0
        )
    if twice in (2, 3):
        second = np.load(D / f"poseX-{k}.npz")
        ss = second["p"]
        times = second["t"]
        ss[:, :, :2] = rectify(i, v, times, ss[:, :, :2])
        ss[:, :, 2] *= 5.35
        pred = interp(times, ss, t)
        if twice == 3:
            p[:, :17, :] = pred
        else:
            dist = norm(p[:, :17, :2] - pred[:, :, :2])
            weight = np.clip(0.36 * (pred[:, :, 2] + 0.1) / (p[:, :17, 2] + 0.1), 0.1, 0.68)
            weight *= np.clip(32 / (dist + 0.001), 0.22, 1.0)
            p[:, :17, :2] += (pred[:, :, :2] - p[:, :17, :2]) * weight[:, :, None]
            p[:, :17, 2] = np.maximum(p[:, :17, 2], pred[:, :, 2] * 0.72) * np.clip(
                30 / (dist + 0.01), 0.4, 1.0
            )
    p[:, :, :2] = gf(p[:, :, :2], 0.69, axis=0)
    return p


def wrist_distance(i):
    return 0.291 if i < 11 else 0.398


def weights(v, a, b):
    return np.clip((v - a) / (b - a), 0.0, 1.0)


def measure(i, t=None, delta=0, twice=True, use_marks=True):
    if t is None:
        t = lin(i)
    dt = shift(i) + delta
    tf, line, w = goodline(i)
    tz, caps, ok = clean_cap(i)
    extra = np.load(D / f"extra{i:02d}.npz")
    # project line points in stabilized reference frame
    xx = np.broadcast_to([127.0, 545.0], (len(tf), 2))
    yy = line[:, 0, None] + line[:, 1, None] * (xx - 360)
    ends = rectify(i, 1, tf, np.stack([xx, yy], -1))
    p, q = ends[:, 0], ends[:, 1]
    slopes = (q[:, 1] - p[:, 1]) / (q[:, 0] - p[:, 0])
    yy = p[:, 1] + (360 - p[:, 0]) * slopes
    ridge = interp(tf, np.stack([yy, slopes], 1), t)
    qual = interp(tf, weights(line[:, 4], 11, 28) * (0.8 + 0.2 * w), t)
    hubs = extra["a"]
    hconf = weights(hubs[:, :, 1], 0.43 if i < 11 else 0.42, 0.76)
    pt = np.stack([hubs[:, :, 0], line[:, 0, None] + (hubs[:, :, 0] - 360) * line[:, 1, None]], -1)
    uv = rectify(i, 1, tf, pt)
    u = uv[:, :, 0].copy()
    for v in range(2):
        diff = abs(median_filter(u[:, v], 7) - u[:, v])
        hconf[:, v] *= weights(15 - diff, 0, 11)
        valid = (hconf[:, v] > 0.03) & (hubs[:, v, 0] > 4) & (hubs[:, v, 0] < 714)
        if valid.sum() > 4:
            u[:, v] = np.interp(tf, tf[valid], u[valid, v])
        hconf[~valid, v] = 0
    u = interp(tf, gf(u, 0.8, axis=0), t)
    hc = interp(tf, hconf, t)
    r = extra["b"]
    pt = rectify(
        i,
        2,
        tz,
        np.stack(
            [
                caps[:, :2],
                r[:, :2],
                caps[:, :2] + np.stack([np.ones(len(caps)) * 60, caps[:, 2] * 60], 1),
            ],
            axis=1,
        ),
    )
    x = interp(tz, pt[:, 0], t + dt)
    xw = interp(tz, np.where(ok, weights(caps[:, 3], 0.21, 0.57), 0.02), t + dt)
    loc = pt[:, 1].copy()
    sc = weights(r[:, 2], 0.42, 0.82)
    for j in range(2):
        sc *= weights(13 - abs(loc[:, j] - median_filter(loc[:, j], 5)), 0, 9)
    valid = sc > 0.04
    if valid.any():
        loc = interp(tz[valid], loc[valid], tz)
    yc = interp(tz, gf(loc, 0.95, axis=0), t + dt)
    yw = interp(tz, sc, t + dt)
    tangent = pt[:, 2] - pt[:, 0]
    slope = interp(tz, gf(tangent[:, 1] / tangent[:, 0], 1.4), t + dt)
    joint = poses(i, 1, t, twice=twice)
    hands = joint[:, [9, 10], :2]
    a, b = camkey(i, 1), camkey(i, 2)
    far = np.zeros((len(t), 2))
    fc = np.zeros(len(t))
    if i > 2:
        ad = np.load(D / f"far{i:02d}.npz")
        r = ad["pt"]
        far_v = rectify(i, 2, tz, r[:, None, :2])[:, 0]
        good = weights(r[:, 2], 0.34, 0.67) * weights(r[:, 3], 0.4, 0.85)
        good *= weights(10 - norm(median_filter(far_v, (5, 1)) - far_v), 0, 7)
        if (good > 0.12).sum() > 5:
            far = interp(tz[good > 0.12], far_v[good > 0.12], t + dt)
            far = gf(far, 0.7, axis=0)
            fc = interp(tz, good, t + dt)
    seam = np.zeros_like(u)
    seamw = np.zeros_like(u)
    if use_marks and i >= 11 and (D / f"seams{i:02d}.npz").exists():
        mk = np.load(D / f"seams{i:02d}.npz")
        seam = interp(mk["t"], mk["x"], t)
        seamw = interp(mk["t"], mk["weight"], t)
        hc *= weights(hc, 0.635, 0.94)
    return dict(
        seam=seam,
        seamw=seamw,
        far=far,
        fc=fc,
        t=t,
        id=i,
        a=a,
        b=b,
        ridge=ridge,
        quality=qual,
        u=u,
        uc=hc,
        tip=x,
        tc=xw,
        hub=yc,
        hc=yw,
        slope=slope,
        hands=hands,
    )


def subsample(obs, index):
    return {k: (v[index] if isinstance(v, np.ndarray) else v) for k, v in obs.items()}


def radii(i):
    return (0.65 if i <= 2 else 0.676), (0.711 if i in (3, 4) or i >= 11 else 0.746)


def initial(obs, cams):
    i = obs["id"]
    a = cams[obs["a"]]
    b = cams[obs["b"]].copy()
    b[4] -= 1.10
    cx = obs["hands"][:, :, 0].mean(1)
    cx = median_filter(cx, 7)
    yy = obs["ridge"][:, 0] + obs["ridge"][:, 1] * (cx - 360)
    x, e = tri(a, b, np.stack([cx, yy], 1), obs["tip"])
    return np.column_stack([x, np.zeros((len(x), 2))])


def raw_res(s, z, cams, handspan=None):
    i = z["id"]
    a = cams[z["a"]]
    b = cams[z["b"]]
    if cams.get("seed", False):
        # Before bundle adjustment these are nominal feature locations on the bar.
        span, side = radii(i)
        collar = 0.675
        mark = 0.2
    else:
        empty, collar, near, outer, mark = cams.get("lengths", [0.65, 0.676, 0.711, 0.746, 0.2])
        span = empty if i <= 2 else collar
        side = outer if 4 < i < 11 else near
    gr = wrist_distance(i) if handspan is None else handspan
    p = pj(a, barpoints(s, [0.39, -0.39, span, -span, gr, -gr, mark, -mark]))
    q = pj(b, barpoints(s, [1.10, side, -collar]))
    signed = p[:, :2, 1] - (p[:, :2, 0] - 360) * z["ridge"][:, 1:2] - z["ridge"][:, :1]
    collar = p[:, 2:4, 0] - z["u"]
    hands = p[:, 4:6, 0] - z["hands"][:, :, 0]
    mid = hands.mean(1)
    tip = q[:, 0] - z["tip"]
    hub = q[:, 1] - z["hub"]
    slope = (q[:, 1, 1] - q[:, 0, 1]) / np.maximum(23.0, q[:, 1, 0] - q[:, 0, 0])
    return np.column_stack(
        [
            signed,
            collar,
            tip,
            hub,
            mid,
            slope - z["slope"],
            s[:, 3:5],
            q[:, 2] - z["far"],
            p[:, 6:8, 0] - z["seam"],
        ]
    )


def getw(z):
    n = len(z["t"])
    sq = z["id"] > 10
    w = np.ones((n, 16))
    w[:, :2] = (0.52 + 0.48 * z["quality"][:, None]) / (1.65 if sq else 1.35)
    w[:, 2:4] = z["uc"] / (5.2 if sq else 3.4)
    w[:, 4:6] = (0.04 + 0.96 * z["tc"][:, None]) / [2.2, 1.9]
    w[:, 6:8] = z["hc"][:, None] / [3.0, 2.3]
    w[:, 8] = 1 / (15 if sq else 13.0)
    w[:, 9] = (0.05 + 0.95 * z["tc"]) / 0.047
    w[:, 10] = 1 / 0.035
    w[:, 11] = 1 / 0.055
    w[:, 12:14] = z["fc"][:, None] / [2.3, 2.5]
    w[:, 14:16] = z["seamw"] / 3.8
    return w


def d2(n):
    return sparse.diags(
        [np.ones(n - 2), -2 * np.ones(n - 2), np.ones(n - 2)], [0, 1, 2], shape=(n - 2, n), format="csr"
    )


def timepen(n, sigma):
    d = d2(n)
    return sparse.kron(d.T @ d, sparse.diags(1 / np.asarray(sigma) ** 2), format="csc")


def solve(i, t=None, delta=0, cams=None, handspan=None, z=None, temporal=True, iterations=6, twice=True):
    if cams is None:
        cams = scene()
    if z is None:
        z = measure(i, t, delta, twice)
    n = len(z["t"])
    s = initial(z, cams)
    w = getw(z)
    I = np.eye(5)
    P = (
        timepen(n, [0.00138, 0.0042, 0.00185, 0.0020, 0.0025])
        if temporal
        else sparse.eye(5 * n, format="csc") * 1e-9
    )
    for it in range(iterations):
        r = raw_res(s, z, cams, handspan)
        J = np.stack([(raw_res(s + 1e-5 * j, z, cams, handspan) - r) * 1e5 for j in I], -1)
        weight = w / np.sqrt(1 + (r * w / (6.0 if it == 0 else 2.5)) ** 2)
        A = J * weight[:, :, None]
        mat = np.swapaxes(A, 1, 2) @ A
        g = (np.swapaxes(A, 1, 2) @ (r * weight)[:, :, None]).reshape(-1)
        H = sparse.bsr_matrix((mat, np.arange(n), np.arange(n + 1)), shape=(5 * n, 5 * n))
        ds = spsolve((H.tocsc() + P), -g - P @ s.ravel()).reshape(n, 5)
        s += ds
    residual = raw_res(s, z, cams, handspan)
    return s, residual, z


def seed(i, z=None):
    # Restrict the first solve to the camera state from room landmarks.
    # This also avoids using old seam estimates when running measure again.
    if z is None:
        z = measure(i, twice=False, use_marks=False)
    cams = unpack(np.array(load(D / "initial_calib.json")))[0]
    cams["seed"] = True
    return solve(i, twice=False, z=z, cams=cams)


def one(i):
    s, res, z = seed(i)
    t = z["t"]
    a = abs(res)
    stats = []
    for part, wt in zip(
        [a[:, :2], a[:, 2:4], a[:, 4:6], a[:, 6:8]],
        [
            np.ones((len(t), 2)),
            z["uc"],
            np.tile(z["tc"][:, None], (1, 2)),
            np.tile(z["hc"][:, None], (1, 2)),
        ],
    ):
        x = part[wt > 0.36]
        stats.append(round(float(np.median(x)), 1) if len(x) else "-")
    print(
        i,
        "bar",
        np.round(np.median(s, axis=0), 3),
        "q",
        np.percentile(s[:, 1], [1, 95]).round(3),
        "med",
        stats,
        "large",
        int(np.sum(norm(res[:, 4:6]) > 8)),
        flush=True,
    )
    np.savez(D / f"barF{i:02d}.npz", t=t, s=s, res=res, w=getw(z))


if __name__ == "__main__":
    ids = list(map(int, sys.argv[1:])) or list(range(1, 16))
    with ProcessPoolExecutor(3) as pool:
        list(pool.map(one, ids))
