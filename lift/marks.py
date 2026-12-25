"""Knurl boundaries visible on the straight portion of the back-squat bar."""

from landmarks import *
from rigid import measure, scene
from cameras import pj, barpoints
from concurrent.futures import ProcessPoolExecutor


def edges(strip):
    y = strip[32:45].astype("float32")
    v = cv2.GaussianBlur(y, (3, 1), 0.48)
    # Require a mostly vertical boundary and evidence inside the shaft
    g = np.linalg.norm(v[:, 2:] - v[:, :-2], axis=2) / 1.732
    h = np.minimum(g, 80.0)
    return np.pad(
        0.48 * np.mean(h, axis=0) + 0.52 * np.mean(np.sort(h, axis=0)[3:10, :], axis=0), [1, 1]
    )


def peaks(s, c):
    lo = int(max(40, c - 53))
    hi = int(min(680, c + 53))
    q = np.arange(lo, hi)
    local = q[(s[q] >= s[q - 1]) & (s[q] > s[q + 1])]
    if not len(local):
        return np.tile([c, 0.1], (4, 1))
    w = s[local] - ((local - c) / 34) ** 2 * 10
    idx = np.argsort(-w)[:4]
    u = local[idx]
    pix = np.column_stack([u, s[u]])
    if len(pix) < 4:
        pix = np.concatenate([pix, np.tile([c, 0.1], (4 - len(pix), 1))])
    return pix


def extract(i):
    cap = Video(i, 1)
    a = measure(i, twice=False)
    t = a["t"]
    s = np.load(D / f"barF{i:02d}.npz")["s"]
    m = scene()[camkey(i, 1)]
    centers = pj(m, barpoints(s, [0.195, -0.195]))
    # Independent window on the two hypotheses for the bar center.
    hands = a["hands"][:, :, 0]
    base = centers[:, :, 0] * 0.32 + 0.68 * (hands.mean(1)[:, None] * 0.48 + 0.52 * hands)
    t0, p, _ = goodline(i)
    vals = []
    for y, u in zip(t, base):
        strip = band(cap.at(y), interp(t0, p, y))
        score = edges(strip)
        vals.append([peaks(score, j) for j in u])
    vals = np.array(vals)
    np.savez(D / f"mark{i:02d}.npz", t=t, peaks=vals, prior=base)
    q = vals[:, :, 0]
    print(
        i,
        np.percentile(q[:, :, 1], [10, 50, 90], axis=0).astype(int).tolist(),
        np.percentile(q[:, :, 0] - base, [10, 50, 90], axis=0).astype(int).tolist(),
        np.percentile(q[:, 0, 0] - q[:, 1, 0], [5, 50, 95]),
        flush=True,
    )
    cap.close()


if __name__ == "__main__":
    with ProcessPoolExecutor(3) as pool:
        list(pool.map(extract, range(11, 16)))
