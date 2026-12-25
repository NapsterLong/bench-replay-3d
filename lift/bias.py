"""Estimate repeatable image-detector vertical offsets on *other* recordings only.

The references used for error reporting never enter the fit. This targets the waistline
bias seen from opposite sides and does not calibrate the model to ground truth.
"""

from ik import *
from scipy.ndimage import gaussian_filter1d as gf
from concurrent.futures import ProcessPoolExecutor


def phase(s):
    y = s[:, 1]
    u, l = np.percentile(y, [90, 5])
    return np.clip((u - y) / (u - l), 0, 1)


def curve(i):
    d = np.load(D / f"baseline{i:02d}.npz")
    u = phase(d["s"])
    out = []
    for j, c in enumerate(camera_pair(i, bundlecams())):
        obs = d["obs"][j][:, [5, 6, 11, 12], :]
        y = d["X"][:, [0, 1, 6, 7]]
        e = obs[:, :, 1] - pj(c, y)[:, :, 1]
        scale = c[0] / ((y - c[4:7]) @ axes(c)[2])
        mm = e / scale
        t = [np.median(mm[abs(u - x) <= 0.12], 0) for x in np.linspace(0, 1, 11)]
        out.append(gf(np.array(t), 0.8, axis=0))
    return np.array(out)


def prepare():
    from validate import validation

    for i in range(1, 16):
        path = D / f"baseline{i:02d}.npz"
        if not path.exists():
            np.savez(path, **build(i, variant=4, twice=True))
    # Preserve the reference run separately so the untuned comparison can be rebuilt.
    out = np.vstack([validation(np.load(D / f"baseline{i:02d}.npz")) for i in range(1, 16)])
    np.savetxt(R / "untuned-compare.csv", out, delimiter=",", fmt="%.3f")
    learned = {i: curve(i) for i in range(1, 16)}
    for i in range(1, 16):
        ids = [j for j in learned if (i - j) % 2 == 0 and (i > 10) == (j > 10) and j != i]
        assert i not in ids
        values = np.median([learned[j] for j in ids], axis=0)
        # Correct only stable components, limit to 80 mm.
        vari = np.median(abs(np.array([learned[j] for j in ids]) - values), axis=0)
        offsets = np.clip(0.80 * values / (1 + (vari / 0.030) ** 2), -0.08, 0.08)
        np.savez(D / f"offset{i:02d}.npz", data=offsets, ids=ids)


def eval_fit(i):
    m = build(i, variant=5)
    from validate import validation
    from experiment import checks

    variants = [build(i, variant=5, anchor=h) for h in (-1.0, 1.0)]
    from metrics import channels

    a = channels(i, m["X"], m["s"])
    b = [channels(i, row["X"], row["s"]) for row in variants]
    stat = checks(m)
    errors = validation(m)
    np.savez(D / f"learned{i:02d}", **m)
    print(
        i,
        "sens bands",
        np.round(
            [np.percentile(np.max([abs(row[k] - a[k]) for row in b], 0), 90) for k in ["hip", "knee"]], 1
        ),
        "2D",
        round(np.median(errors[:, :][errors[:, 2] <= 3, 3]), 1),
        "3d",
        round(stat[1], 2),
        flush=True,
    )
    return errors, stat


if __name__ == "__main__":
    prepare()
    with ProcessPoolExecutor(2) as pool:
        data = list(pool.map(eval_fit, range(1, 16)))
    err, stats = zip(*data)
    np.savetxt(R / "learned-compare.csv", np.vstack(err), delimiter=",", fmt="%.4f")
    np.savetxt(R / "learned-metrics.csv", np.array(stats), delimiter=",", fmt="%.4f")
