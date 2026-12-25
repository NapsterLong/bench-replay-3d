from base import *
from scipy.ndimage import gaussian_filter1d as gf, median_filter
from motion import rectify


def seams(i):
    g = np.load(D / f"mark{i:02d}.npz")
    t = g["t"]
    pr = g["prior"]
    a = g["peaks"]
    pair = np.stack(np.meshgrid(np.arange(4), np.arange(4)), axis=-1).reshape(-1, 2)
    x = np.stack([a[:, j, pair[:, j], 0] for j in range(2)], axis=-1)
    scores = np.stack([a[:, j, pair[:, j], 1] for j in range(2)], -1)
    e = x - pr[:, None, :]
    target = np.array([228, 200, 217, 208, 224])[i - 11]
    if i % 2:
        e = e - [9, -3]
    else:
        e = e - [-1, 4]
    width = x[..., 0] - x[..., 1]
    score = (
        np.sum(np.minimum(abs(e) / 19, 4) ** 1.65 - np.minimum(scores / 20, 1.75), 2)
        + np.minimum(abs(width - target) / 11, 5) ** 1.48
    )
    path = np.zeros(score.shape, int)
    tot = score[0]
    for j in range(1, len(t)):
        diff = x[j, None] - x[j - 1, :, None]
        mat = np.log(1 + (diff / 5.1) ** 2).sum(-1) * 1.6
        mat += tot[:, None]
        path[j] = mat.argmin(0)
        tot = mat.min(0) + score[j]
    ix = np.zeros(len(t), int)
    ix[-1] = tot.argmin()
    for j in range(len(t) - 1, 0, -1):
        ix[j - 1] = path[j, ix[j]]
    vals = x[np.arange(len(t)), ix]
    strength = scores[np.arange(len(t)), ix]
    var = abs(vals - median_filter(vals, (9, 1)))
    wt = np.clip((strength - 6) / 17, 0.0, 1.0) * np.clip((7 - var) / 5, 0.0, 1.0)
    # If width is inconsistent, retain the less frequently occluded boundary.
    wt[:, 0] *= np.clip((24 - abs(vals[:, 0] - vals[:, 1] - target)) / 14, 0.0, 1.0)
    q = np.load(D / f"line{i:02d}.npz")
    line = interp(q["t"], q["val"], t)
    points = np.stack([vals, line[:, 0, None] + (vals - 360) * line[:, 1, None]], axis=-1)
    out = rectify(i, 1, t, points)
    return t, out[:, :, 0], wt


if __name__ == "__main__":
    for i in range(11, 16):
        t, x, w = seams(i)
        valid = w.min(1) > 0.25
        print(
            i, len(t), valid.sum(), np.percentile(x[valid, 0] - x[valid, 1], [1, 5, 50, 95, 99]).round(1)
        )
        np.savez(D / f"seams{i:02d}.npz", t=t, x=x, weight=w)
