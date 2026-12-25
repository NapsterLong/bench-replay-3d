from base import *
from concurrent.futures import ProcessPoolExecutor
from scipy.ndimage import median_filter, gaussian_filter1d
import time


def ref(i, v):
    return (3 if (i < 11 or v == 1) else 11, v)


def refim(i, v):
    return cv2.imread(str(R / f"base{ref(i, v)[0]}-{v}.jpg"), 0)


def static_mask(i, v):
    mask = np.ones((1280, 720), np.uint8) * 255
    if v == 1:
        mask[324:1090, 5:646] = 0
        mask[470:850, 610:] = 0
        if i >= 11:
            mask[175:1220, 53:661] = 0
    else:
        if i < 11:
            mask[300:868, 50:578] = 0
            mask[390:784, 520:] = 0
        else:
            mask[288:817, 120:563] = 0
            mask[432:790, 553:] = 0
    mask[:6] = 0
    mask[-6:] = 0
    mask[:, 0:6] = 0
    mask[:, -6:] = 0
    return mask


def apply(H, p):
    q = np.einsum("...ik,...jk->...ji", H, np.concatenate([p, np.ones_like(p[..., :1])], -1))
    return q[..., :2] / q[..., 2:]


def relocate(i, v, src, im):
    s = cv2.SIFT_create(nfeatures=3500)
    mask = static_mask(i, v)
    mask2 = static_mask(3 if v == 1 else i, v)
    if v == 1:
        mask = mask2.copy()
    pts, des = s.detectAndCompute(src, mask)
    dst, vec = s.detectAndCompute(im, mask)
    pairs = cv2.BFMatcher().knnMatch(des, vec, k=2)
    ties = [p for p, q in pairs if p.distance < q.distance * 0.76]
    if len(ties) < 4:
        return np.eye(3), 0, 999
    a, b = [
        np.array(k, np.float32)
        for k in ([pts[p.queryIdx].pt for p in ties], [dst[p.trainIdx].pt for p in ties])
    ]
    H, inside = cv2.estimateAffinePartial2D(a, b, method=cv2.RANSAC, ransacReprojThreshold=2.4)
    if H is None:
        return np.eye(3), 0, 999
    H = np.vstack((H, [0, 0, 1]))
    d = norm(apply(H, a) - b)
    m = d < 3.0
    if m.sum() > 30 and (np.ptp(a[m, 1]) > 540):
        h, ok = cv2.findHomography(a[m], b[m], cv2.RANSAC, 2.3)
        if h is not None:
            grid = np.array([[65, 370], [620, 470], [630, 1100], [90, 1020], [340, 650]], float)
            if norm(apply(h, grid) - apply(H, grid)).max() < 4:
                H = h
    return H, int(m.sum()), float(np.median(norm(apply(H, a[m]) - b[m])))


def background(pair):
    i, v = pair
    nm = key(i, v)
    cap = Video(i, v)
    l, r, d = load(N / "capture.json")[str(i)]
    target = (l + r) / 2 + (v - 1) * d
    k0 = cap.ind(target)
    im = cap.get(k0, True)
    h, num, err = relocate(i, v, refim(i, v), im)
    pts = cv2.goodFeaturesToTrack(
        im, 350, qualityLevel=0.0006, minDistance=12, mask=static_mask(i, v), blockSize=7
    )
    ids = np.arange(0, cap.n, 15)
    grid = np.float32([[360, 640], [42, 370], [32, 1120], [639, 1010]])

    def shift(idx):
        cur = cap.get(idx, True)
        y, ok, e = cv2.calcOpticalFlowPyrLK(im, cur, pts, None, winSize=(19, 19), maxLevel=2)
        u = (ok.ravel() > 0) & (e.ravel() < 19.0)
        if u.sum() < 4:
            return np.eye(3), 0
        mat, wt = cv2.estimateAffinePartial2D(pts[u], y[u], method=cv2.RANSAC, ransacReprojThreshold=1.6)
        return (np.vstack((mat, [0, 0, 1.0])), np.sum(wt)) if mat is not None else (np.eye(3), 0)

    seq, counts = zip(*(shift(i) for i in ids))
    seq = np.array(seq)
    shifts = apply(seq, grid) - grid
    times = cap.t[ids]
    warp = seq @ h
    np.savez(D / f"stab-{nm}.npz", t=times, H=warp, A=seq, H0=h, j=k0, n=counts, anchors=num, err=err)
    print(
        nm,
        num,
        round(err, 2),
        "H0",
        np.round((apply(h, grid) - grid)[0], 1),
        "range",
        np.ptp(shifts[:, 0], 0).round(2),
        "wobble",
        np.percentile(norm(shifts), 98).round(2),
        "track",
        np.percentile(counts, 20),
        flush=True,
    )
    cap.close()


if __name__ == "__main__":
    with ProcessPoolExecutor(3) as pool:
        list(pool.map(background, [(i, v) for i in range(1, 16) for v in (1, 2)]))
