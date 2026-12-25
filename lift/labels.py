"""Export image-only landmark crops with fixed grid for a human reviewer."""

from base import *
from rigid import *
from motion import forward
from scipy.signal import find_peaks


def markframe(i, trial):
    m = np.load(D / f"trial{i:02d}.npz")
    s = m["s"]
    t = m["t"]
    peaks = find_peaks(-s[:, 1], distance=48, prominence=0.245)[0]
    j = peaks[(i + 2 if trial == 0 else i + 4) % len(peaks)]
    f = int(j + ([-19, -7, 0, 9, 18][i % 5] if trial == 0 else [5, 14, -29, -14, -1][i % 5]))
    while (f - 9) % 23 in (0, 1, 22):
        f += 2
    return f, t[f]


def make(trial):
    rng = np.random.default_rng(8923 + trial)
    records = {}
    images = []
    for i in range(1, 16):
        j, t = markframe(i, trial)
        sq = i > 10
        frames = [t, t + shift(i)]
        ims = [Video(i, v + 1).at(tt) for v, tt in enumerate(frames)]
        q = []
        for v, tt in enumerate(frames):
            obs = np.load(D / ("coarse" + key(i, v + 1) + ".npz"))
            q.append(interp(obs["t"], obs["p"], tt))
        crude = np.load(D / f"cap{i:02d}.npz")
        x, y = interp(crude["t"], crude["prior"], frames[1])[:2]
        hub = load(N / "far.json")["x"][i]
        far_y = 0.45 * (y - 645) + 643 if i <= 10 else 0.631 * (y - 460) + 518
        targets = [
            (1, *q[0][14, :2]),
            (1, *q[0][13, :2]),
            (2, *q[1][13, :2]),
            (2, *q[1][7, :2]),
            (2, x, y),
            (2, hub if hub else x + 99, far_y if hub else y + 0.14 * (660 - y)),
        ]
        cuts = []
        spec = []
        for k, (v, cx, cy) in enumerate(targets):
            x = int(np.clip(round(cx) - 80 + rng.integers(-23, 24), 0, 560))
            y = int(np.clip(round(cy) - 80 + rng.integers(-20, 20), 0, 1120))
            crop = ims[v - 1][y : y + 160, x : x + 160].copy()
            for u in range(20, 160, 20):
                for w in range(20, 160, 20):
                    col = (246, 209, 15) if u == 80 or w == 80 else (61, 110, 242)
                    cv2.drawMarker(crop, (u, w), col, 0, 3, 1)
            cv2.rectangle(crop, (0, 0), (159, 159), (255, 255, 255))
            cv2.putText(crop, str(i), (1, 13), 0, 0.45, (0, 0, 0), 2, 16)
            cv2.putText(crop, str(i), (1, 13), 0, 0.45, (0, 255, 255), 1, 16)
            cuts.append(crop)
            spec.append([v, x, y])
        images.append(np.hstack(cuts))
        records[i] = dict(idx=j, t=frames, roi=spec)
        if i % 5 == 0:
            sheet(images, "digit" + str(trial) + "-" + str(i // 5), 1)
            images = []
    dump(N / f"grid{trial}.json", records)


if __name__ == "__main__":
    make(0)
    make(1)
