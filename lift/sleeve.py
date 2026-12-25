"""Locate the dark bore and cylindrical shoulders of the nearest sleeve in the oblique view."""

from base import *
from scipy.ndimage import gaussian_filter1d as gf
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import time


# The two regions are unoccluded calibration samples of the same cylindrical sleeve.
@lru_cache(8)
def template(sq):
    f = R / ("tip11.jpg" if sq else "tip3.jpg")
    x, y, m = (172, 59, 0.21) if sq else (129, 247, -0.021)
    img = cv2.imread(str(f), 0)
    h = 9 if sq else 12
    yy, xx = np.mgrid[-h : h + 1, -5:48]
    face = cv2.remap(img, (xx + x).astype("float32"), (y + yy + xx * m).astype("float32"), 1)
    return face


@lru_cache(128)
def kernels(sq, angle):
    h = 9 if sq else 12
    face = template(sq)
    # Only the rim, dark gap and shaft texture; no white or black background is assumed.
    q = face.astype("float32")
    q[:, 0:4] = 99
    yy, xx = np.mgrid[-14:15, -6:49]
    r = (yy - angle * (xx - 16)) + h
    core = cv2.remap(
        q, (xx + 5).astype("float32"), r.astype("float32"), 1, borderMode=cv2.BORDER_REPLICATE
    )
    bg = 93.0
    core[(r < 0) | (r > 2 * h) | (xx < -4) | (xx > 46)] = bg
    return cv2.resize(core, (28, 15), interpolation=cv2.INTER_AREA)


def detect(g, sq=False, move=False, center=None):
    x0, x1, y0, y1 = (
        (75, 254, 360, 740) if sq else ((125, 305, 514, 989) if move else (14, 254, 520, 997))
    )
    if center is not None:
        xc, yc = map(round, center)
        x0 = max(5, xc - 54)
        x1 = min(g.shape[1] - 24, xc + 94)
        y0 = max(24, yc - 65)
        y1 = min(g.shape[0] - 32, yc + 65)
    sub = g[y0:y1, x0:x1]
    small = cv2.resize(sub, ((x1 - x0) // 2, (y1 - y0) // 2), interpolation=cv2.INTER_AREA).astype(
        "float32"
    )
    step0 = 0.22 if sq else -0.04
    n = x1 - x0
    v0 = 460 if sq else 660
    rate = 0.00155 if sq else 0.0016
    allhits = []
    for m in np.arange(0.02 if sq else -0.425, 0.354 if sq else 0.12, 0.067):
        t0 = v0 + (step0 - m) / rate
        ystart = max(0, int((t0 - 106 - y0) / 2) - 15)
        yend = min(len(small), int((t0 + 106 - y0) / 2) + 16)
        if yend - ystart < 18:
            continue
        res = cv2.matchTemplate(small[ystart:yend], kernels(sq, float(m)), cv2.TM_CCOEFF_NORMED)
        # geometric and appearance cues for the sleeve end
        j0 = int(round(7 - 8 * m))
        ix = 3
        dark = small[ystart + j0 : ystart + j0 + res.shape[0], ix : ix + res.shape[1]]
        res -= np.maximum(dark - 58, 0) * 0.0028
        res -= np.minimum(
            np.abs(y0 + (np.arange(len(res))[:, None] + ystart + j0) * 2 - t0) * 0.00079, 0.16
        )
        if center is not None:
            res -= ((x0 + 2 * np.arange(res.shape[1]) + 6 - center[0]) / 53) ** 2 * 0.26
            res -= (
                (y0 + 2 * (np.arange(res.shape[0])[:, None] + ystart) + 14 - 16 * m - center[1]) / 52
            ) ** 2 * 0.24
        _, sc, _, (u, v) = cv2.minMaxLoc(res)
        allhits.append([sc, x0 + 2 * u + 6, y0 + 2 * (ystart + v) + 14 - 16 * m, m])
    if not allhits:
        return [center[0], center[1], 0.0, -0.1, 0.0]
    cand = max(allhits)
    sc, x, y, m = cand
    x = int(x)
    y = round(y)
    # refine the instantaneous shaft slope and center by robust silhouette profile
    length = 64 if sq else 80
    xs = np.arange(7, length)
    yy = np.arange(-17, 18)
    h = 6 if sq else 9
    r = y + np.round(xs * m).astype(int)
    u = (x + xs)[None, :]
    v = yy[:, None] + r
    p = g[v, u].astype(np.float32)
    hi = cv2.GaussianBlur(p, (3, 3), 0.7)
    dy = hi[2:] - hi[:-2]
    scores = []
    for sgn in [-1, 1]:
        target = sgn * h + np.arange(-5, 6)
        prof = np.abs(dy[target + 16, :])
        pk = np.argmax(prof - 0.9 * (np.arange(-5, 6)[:, None] ** 2), axis=0)
        py = target[pk] + r
        val = prof[pk, np.arange(len(xs))]
        scores.append([py, val])
    (py1, s1), (py2, s2) = scores
    rad = (py2 - py1) * 0.5
    w = np.sqrt(np.minimum(s1, 85) * np.minimum(s2, 85)) * np.exp(-(((rad - h) / 2.25) ** 2))
    A = np.stack([np.ones(len(xs)), xs], 1)
    cen = (py1 + py2) * 0.5
    if np.sum(w) > 80:
        fit = np.linalg.lstsq(A * w[:, None], cen * w, rcond=None)[0]
        if abs(fit[0] - y) < 4 and abs(fit[1] - m) < 0.10:
            y, m = fit
    # Fit the dark elliptic face using a soft centroid
    a, b = np.mgrid[-h : h + 1, -6:7]
    pix = g[a + round(y), b + x].astype(np.float32)
    w0 = np.maximum(0.0, 95 - pix) * np.exp(-0.24 * ((a / h) ** 2 + (b / 5) ** 2))
    dx = np.sum(b * w0) / max(1, w0.sum())
    dy = np.sum(a * w0) / max(1, w0.sum()) + round(y) - y
    return [x + dx, y + dy * 0.52, m, sc, np.mean(w)]


def run(i):
    path = D / f"tip{i:02d}.npz"
    if path.exists():
        return
    l, r, d = load(N / "capture.json")[str(i)]
    cap = Video(i, 2)
    ix = np.where((cap.t >= l + d - 0.7) & (cap.t <= r + d + 0.7))[0]
    vals = []
    ts = time.time()
    for f in ix:
        im = cap.get(f, True)
        a = detect(im, i > 10, i == 1 or i == 2 and cap.t[f] < 25)
        vals.append(a)
    cap.close()
    a = np.array(vals)
    np.savez(path, t=cap.t[ix], ix=ix, val=a)
    print(
        i,
        len(ix),
        round(time.time() - ts, 1),
        np.percentile(a[:, [0, 1, 3]], [5, 50, 95], axis=0).round(2).tolist(),
        "jumps",
        np.sum(norm(np.diff(a[:, :2], axis=0)) > 32),
        flush=True,
    )


if __name__ == "__main__":
    order = [3, 11, 1, 2, 6, 14, 15, 5, 4, 8, 7, 10, 9, 12, 13]
    if len(sys.argv) > 1:
        order = list(map(int, sys.argv[1:]))
    with ProcessPoolExecutor(3) as pool:
        list(pool.map(run, order))
