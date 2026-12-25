"""Estimate local camera motion relative to a stationary scene, including a mid-take pan."""

from base import *
from stabilize import apply
from scipy.ndimage import median_filter, gaussian_filter1d as gf
from cameras import camera_label
from functools import lru_cache


def pan():
    cap = Video(2, 2)
    ref = cap.at(34.0, True)
    s = cv2.SIFT_create(nfeatures=3000, contrastThreshold=0.020)
    mask = np.zeros_like(ref)
    mask[110:515] = 255
    mask[293:799, :249] = 255
    mask[530:765, :270] = 255
    mask[876:1150] = 255
    mask[:, :8] = 0
    mask[:, 710:] = 0
    k, d = s.detectAndCompute(ref, mask)
    pts = np.array([z.pt for z in k])
    grid = np.array(
        [[115.0, 604.0], [320, 695], [470, 710], [230, 823], [85, 863], [180, 420], [360, 415]]
    )
    hs = []
    ts = []
    errors = []
    ids = np.unique(
        np.r_[np.arange(cap.ind(14.0), cap.ind(29), 12), np.arange(cap.ind(21.0), cap.ind(27.0), 2)]
    )
    for j in ids:
        y = cap.get(j, True)
        k2, v = s.detectAndCompute(y, None)
        ties = [
            z[0] for z in cv2.BFMatcher().knnMatch(d, v, k=2) if z[0].distance < z[1].distance * 0.77
        ]
        a = pts[[p.queryIdx for p in ties]]
        b = np.array([k2[p.trainIdx].pt for p in ties])
        h, m = cv2.findHomography(a, b, cv2.RANSAC, 3.0)
        if m.sum() < 24:
            continue
        err = norm(apply(h, a) - b)
        hs.append(h)
        ts.append(cap.t[j])
        errors.append([m.sum(), np.median(err[m.ravel() > 0])])
    H = np.array(hs)
    t = np.array(ts)
    errors = np.array(errors)
    np.savez(D / "pan.npz", t=t, H=H, err=errors)
    print(len(H), np.percentile(errors, [10, 50, 90], axis=0))
    print(
        np.column_stack([t, apply(H, grid)[:, 0, 0] - 115, apply(H, grid)[:, 0, 1] - 604, errors])[
            ::7
        ].round(2)
    )
    cap.close()


@lru_cache(40)
def init_map(i, v):
    z = np.load(D / f"stab-{key(i, v)}.npz")
    h = z["A"].copy()
    t = z["t"]
    a = load(N / "sets.json")[str(i)]
    if i == 2 and v == 2:
        p = np.load(D / "pan.npz")
        h = p["H"]
        t = p["t"]
        diff = apply(h, np.array([[165.0, 690.0]]))[:, 0, 0] - 165
        sel = (diff > -0.59) & (diff < 126.0)
        h = h[sel]
        t = t[sel]
        h = gf(median_filter(h, (3, 1, 1)), 0.68, axis=0)
        h = np.concatenate((h, [np.eye(3)]))
        t = np.r_[t, 30.0]
    else:
        keep = z["n"] >= 12
        h = h[keep]
        t = t[keep]
        h = gf(median_filter(h, (3, 1, 1)), 0.88, axis=0)
        if (v == 1 and i < 13 or v == 2 and i not in (1, 2)) and z["anchors"] > 48:
            shift = z["H0"]
            if v == 1 or i >= 11:
                h = h @ shift
        if v == 2 and i == 1:
            # geometry defined on the still at 6 s
            h = h @ np.linalg.inv(h[np.argmin(abs(t - 6))])
    return t, h


def xforms(i, v, t):
    # The base of the moving view is the final tripod position.
    x, y = init_map(i, v)
    return interp(x, y, t)


def camkey(i, v):
    return "B" if (i == 2 and v == 2) else camera_label(i, v)


def rectify(i, v, t, pt):
    return apply(np.linalg.inv(xforms(i, v, t)), pt)


def forward(i, v, t, pt):
    return apply(xforms(i, v, t), pt)


if __name__ == "__main__":
    pan()
