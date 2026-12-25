"""Independent subpixel image-bar measurements for upright front and rear views."""

from base import *
from scipy.ndimage import gaussian_filter1d as gf, median_filter
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import time


def pa(i, v, t):
    k = key(i, v)
    p = np.load(D / f"coarse{k}.npz")
    return interp(p["t"], p["p"], t)


@lru_cache(20)
def design(sq, c, width):
    x = (np.arange(-0.135, 0.30, 0.0085))[:, None]
    u = np.r_[np.arange(14, 237, 4), np.arange(471, 707, 4)] if sq else np.arange(125, 491, 4)
    off = np.rint(x * (u - 360)).astype("int32")
    ofs = off.min()
    off -= ofs
    return u, off, ofs, x.reshape(-1)


def line(im, g, sq=False, range_extra=0):
    # Central shaft at x=360. Subsample only for the initial Hough search.
    hw = 13 if sq else 9
    g = int(np.clip(g, 186, 1120))
    span = (105 if sq else 78) + range_extra
    start = max(2, g - span)
    end = min(g + span, 1276)
    u, off, m, slopes = design(sq, 0, 0)
    start = max(start, 20 - m)
    end = min(end, 1259 - m - off.max())
    roi = im[start + m - 16 : end + m + off.max() + 16]
    sm = cv2.GaussianBlur(roi, (5, 3), 0.72).astype("float32")
    # A metal bar has two narrow parallel silhouettes.
    der = abs(sm[2:] - sm[:-2])
    e = cv2.dilate(np.minimum(der, 80), np.ones((3, 1), "uint8"))
    edge = e[15:-15]

    def shift(r):
        return e[15 + r : len(e) - 15 + r]

    cand = []
    for r in [6, 8] if sq else [4, 5]:
        a, b = shift(-r), shift(r)
        cand.append(0.34 * (a + b) + np.minimum(a, b) - 0.24 * edge)
    s = np.maximum(*cand)
    h = end - start
    # Accumulate a band of line scores using shifted vertical profiles
    scores = np.zeros((len(slopes), h), np.float32)
    # independent of the background brightness
    prof = np.ascontiguousarray(s[:, u].T)
    A = np.arange(len(u))[None, :, None]
    for j in range(0, len(slopes), 14):
        x = off[j : j + 14, :, None] + np.arange(h)[None, None]
        scores[j : j + len(x)] = prof[A, x].mean(1)
    scores = cv2.GaussianBlur(scores, (3, 3), 0.68)
    penalty = (0.4 if sq else 0.55) * (slopes[:, None] - 0.075) ** 2 * 300 + np.minimum(
        abs(np.arange(start, end) - g) * 0.14, 13
    )
    j, k = np.unravel_index(np.argmax(scores - penalty), scores.shape)
    y0 = float(start + k)
    m0 = float(slopes[j])
    p = [y0, m0]
    # IRLS on both sides of the bar in each column, allowing for zoom
    xs = np.arange(8, 713, 2) if sq else np.arange(107, 501, 2)
    if sq:
        xs = xs[(xs < 239) | (xs > 465)]
    x = xs - 360
    h0 = 7.1 if sq else 4.75
    u0 = start + m - 16
    for it in range(3):
        y = y0 + x * m0
        d = 5 if not it else 3
        r = np.rint(y - u0 - 1).astype(int)[:, None]
        scan = np.arange(-d, d + 1)
        best = []
        for sign in [-1, 1]:
            yy = np.clip(r + int(round(sign * h0)) + scan, 1, der.shape[0] - 2)
            e0 = der[yy, xs[:, None]]
            j0 = np.argmax(e0 - 0.48 * scan**2, 1)
            ly = yy[np.arange(len(xs)), j0]
            a, b, c = der[ly - 1, xs], der[ly, xs], der[ly + 1, xs]
            px = ly + 1 + u0 + 0.5 * (c - a) / np.maximum(a + b + c, 1.0)
            best.append((px, b))
        (up, wa), (lo, wb) = best
        center = (up + lo) / 2
        radius = (lo - up) / 2
        w = (
            np.sqrt(np.minimum(wa, 77) * np.minimum(wb, 77))
            * np.exp(-0.5 * ((radius - h0) / 1.7) ** 2)
            / (1 + ((center - y) / 2.8) ** 2)
        )
        A = np.stack((np.ones_like(x), x), axis=1)
        fit = np.linalg.lstsq(A * w[:, None], center * w, rcond=None)[0]
        if w.sum() < 100:
            break
        y0, m0 = fit
        h0 = 0.48 * h0 + 0.52 * (w @ radius) / w.sum()
    return [y0, m0, h0, scores[j, k], np.mean(w), np.mean(abs(center - y) < 1.4)]


def front(i):
    cap = Video(i, 1)
    l, r, d = load(N / "capture.json")[str(i)]
    dest = D / f"line{i:02d}.npz"
    if dest.exists():
        return
    ix = np.where((cap.t >= l - 0.2) & (cap.t <= r + 0.2))[0]
    tt = cap.t[ix]
    p = pa(i, 1, tt)
    s = i >= 11
    g = np.mean(p[:, 9:11, 1], 1) + (-36 if s else 27)
    if s:
        g = 0.68 * g + 0.32 * (np.mean(p[:, 5:7, 1], 1) - 42)
    g = gf(median_filter(g, 3), 1)
    vals = []
    t0 = time.time()
    for j, (f, y) in enumerate(zip(ix, g)):
        im = cap.get(f, True)
        a = line(im, y, s)
        vals.append(a)
    v = np.array(vals)
    print(
        i,
        "line",
        np.round(np.percentile(v, [10, 50, 90], axis=0)[:, [0, 1, 2, 4]], 2).tolist(),
        round(time.time() - t0, 1),
        flush=True,
    )
    np.savez(dest, t=tt, ix=ix, val=v, g=g)
    cap.close()


if __name__ == "__main__":
    ii = (
        list(map(int, sys.argv[1:]))
        if len(sys.argv) > 1
        else [3, 11, 1, 2, 12, 4, 5, 14, 6, 7, 8, 9, 10, 13, 15]
    )
    with ProcessPoolExecutor(3) as pool:
        list(pool.map(front, ii))
