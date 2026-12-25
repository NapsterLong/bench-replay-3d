from base import *
from motion import *
from refinetrack import goodline, clean_cap
from concurrent.futures import ProcessPoolExecutor
import time


def band(im, p, h=38):
    x, y = np.meshgrid(np.arange(720), np.arange(-h, h + 1))
    yy = p[0] + (x - 360) * p[1] + y
    return cv2.remap(im, x.astype("float32"), yy.astype("float32"), cv2.INTER_LINEAR)


def feature(im):
    b, g, r = cv2.split(im.astype(np.float32))
    return np.stack(
        (cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype("float32") * 0.72, (g - (r + b) * 0.5) * 1.65),
        axis=-1,
    )


@lru_cache(3)
def collars(kind):
    templates = [[], []]
    a = load(N / "templates.json")
    for id in [[1, 2], [3, 4, 5, 6], [11, 12, 13, 14]][kind]:
        t, x, z = a[str(id)]
        cap = Video(id, 1)
        timing, lines, ok = goodline(id)
        img = band(cap.at(t), interp(timing, lines, t))
        cap.close()
        for j, cx in enumerate([z, x]):
            if cx < 4:
                continue
            r = 30 if kind == 2 else 17 if kind == 1 else 14
            sub = cv2.copyMakeBorder(img, 0, 0, 44, 44, cv2.BORDER_REFLECT)
            p = feature(sub[38 - r : 39 + r, 44 + cx - r : 45 + cx + r])
            if min(719 - cx, cx) < r * 0.54:
                continue
            templates[j].append(p)
            templates[1 - j].append(np.ascontiguousarray(p[:, ::-1]))
    return templates


def measure(front, kind):
    # Responses are relative to the centres of visible metal hubs.
    r = 30 if kind == 2 else 17 if kind == 1 else 14
    out = []
    for j, templates in enumerate(collars(kind)):
        lo, hi = (
            ((445, 655) if not j else (0, 200)) if kind != 2 else ((565, 720) if not j else (0, 132))
        )
        a = feature(front[38 - r - 6 : 39 + r + 6, lo:hi])
        a = cv2.copyMakeBorder(a, 0, 0, r, r, cv2.BORDER_REPLICATE)
        res = np.maximum.reduce([cv2.matchTemplate(a, ref, cv2.TM_CCOEFF_NORMED) for ref in templates])
        _, sc, _, (x, y) = cv2.minMaxLoc(res)
        # half-pixel parabolic refinement
        if 0 < x < res.shape[1] - 1:
            q = res[y, x - 1 : x + 2]
            x += np.clip((q[2] - q[0]) / max(1e-6, (2 * q[1] - q[0] - q[2]) * 2), -0.5, 0.5)
        out.append([lo + x, sc, y - 6])
    return out


@lru_cache(32)
def template2(kind):
    specs = load(N / "templates.json")["oblique"]
    ts = []
    for i, t, u, v in [specs[k] for k in [[0], [1], [2, 3]][kind]]:
        vid = Video(i, 2)
        a = vid.at(t)
        h = 26 if kind < 2 else 20
        sub = a[v - h : v + h + 1, u - h : u + h + 1]
        ts.append(feature(sub))
        vid.close()
    return ts


def rearhub(im, q, i):
    kind = 0 if i in [3, 4] else 1 if i <= 10 else 2
    ref = template2(kind)
    x, y, m = q[:3]
    if i <= 2:
        return [0, 0, 0]
    dist = 109 if kind == 0 else 102 if kind == 1 else 79
    x, y = round(x + dist), round(y + m * dist)
    h = ref[0].shape[0] // 2
    dx = 31
    dy = 19
    part = feature(im[y - dy - h : y + dy + h + 1, x - dx - h : x + dx + h + 1])
    if part.shape[:2] != (2 * (dy + h) + 1, 2 * (dx + h) + 1):
        return [0, 0, 0]
    score = np.maximum.reduce([cv2.matchTemplate(part, r, cv2.TM_CCOEFF_NORMED) for r in ref])
    pen = (
        np.square(np.arange(-dx, dx + 1) / 38)[None, :] * 0.19
        + np.square(np.arange(-dy, dy + 1) / 24)[:, None] * 0.32
    )
    _, v, _, (a, b) = cv2.minMaxLoc(score - pen)
    return [x - dx + a, y - dy + b, score[b, a]]


def measure_pair(i):
    t0 = time.time()
    store = D / f"extra{i:02d}.npz"
    if store.exists():
        return
    f = Video(i, 1)
    b = Video(i, 2)
    tf, lines, ok = goodline(i)
    tb, tips, valid = clean_cap(i)
    kind = 0 if i <= 2 else (1 if i <= 10 else 2)
    hubs = np.array([measure(band(f.at(t), line), kind) for t, line in zip(tf, lines)])
    other = np.array([rearhub(b.at(t), q, i) for t, q in zip(tb, tips)])
    np.savez(store, a=hubs, b=other, tf=tf, tb=tb)
    print(
        i,
        np.percentile(hubs[:, :, 0], [10, 50, 90], axis=0).round().astype(int).tolist(),
        np.median(hubs[:, :, 1], axis=0).round(2),
        np.median(other[:, 2]).round(2),
        round(time.time() - t0, 1),
        flush=True,
    )
    f.close()
    b.close()


if __name__ == "__main__":
    order = (
        [3, 11, 1, 2, 5, 12, 6, 14, 4, 7, 8, 9, 10, 13, 15]
        if not sys.argv[1:]
        else list(map(int, sys.argv[1:]))
    )
    with ProcessPoolExecutor(3) as ex:
        list(ex.map(measure_pair, order))
