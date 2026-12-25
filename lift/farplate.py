from landmarks import *
from scipy.ndimage import gaussian_filter1d as gf
from concurrent.futures import ProcessPoolExecutor


@lru_cache(4)
def buildbank(sq):
    temps = []
    for i, t, x, y in load(N / "far.json")["samples"]:
        if sq != (i > 10):
            continue
        cap = Video(i, 2)
        im = cap.at(t)
        cap.close()
        size = 25 if sq else 29
        a = feature(im[y - size : y + size + 1, x - size : x + size + 1])
        temps.append(a)
    return temps


def find(img, x, y, sq):
    bank = buildbank(sq)
    w = 51
    h = 39
    u, v = round(x), round(y)
    k = bank[0].shape[0] // 2
    r = feature(img[v - h - k : v + h + k + 1, u - w - k : u + w + k + 1])
    res = np.maximum.reduce([cv2.matchTemplate(r, s, cv2.TM_CCOEFF_NORMED) for s in bank])
    score = (
        res
        - 0.104 * (np.arange(-w, w + 1)[None, :] / 51) ** 2
        - 0.09 * (np.arange(-h, h + 1)[:, None] / 39) ** 2
    )
    _, _, _, (a, b) = cv2.minMaxLoc(score)
    jx, jy = u - w + a, v - h + b
    # green disk needs to exist in a small band just outside the hub
    zone = r[b + 3 : b + 2 * k - 3, a + 2 * k - 8 : a + 2 * k - 1, 1]
    valid = np.mean(zone > 21.0)
    return [jx, jy, res[b, a], valid]


def extract(i):
    m = load(N / "far.json")
    cap = Video(i, 2)
    data = np.load(D / f"cap{i:02d}.npz")
    t, pts, valid = clean_cap(i)
    dest = D / f"far{i:02d}.npz"
    if dest.exists():
        return
    x = m["x"][i]
    y = 0.45 * (pts[:, 1] - 645) + 643 if i < 11 else 0.631 * (pts[:, 1] - 460) + 518
    ret = np.array([find(cap.get(f), x, c, i > 10) for f, c in zip(data["ix"], y)])
    good = (ret[:, 2] > 0.4) & (ret[:, 3] > 0.52)
    print(
        i,
        "good",
        round(good.mean(), 2),
        "far",
        np.percentile(ret[good, :2], [5, 50, 95], axis=0).round().astype(int).tolist(),
        "score",
        np.median(ret[:, 2]).round(2),
        flush=True,
    )
    np.savez(dest, t=t, pt=ret)
    cap.close()


if __name__ == "__main__":
    with ProcessPoolExecutor(3) as pool:
        list(pool.map(extract, [11, 13, 14, 12, 15, 3, 4, 5, 6, 7, 8, 9, 10]))
