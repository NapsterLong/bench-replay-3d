from rigid import *
from bundle import topo


def raw(i, cams, t, twice=True, delay=0.0):
    q = poses(i, 1, t, twice=twice)
    r = poses(i, 2, t + shift(i) + delay, twice=twice)
    a, b = (cams[camkey(i, v)] for v in [1, 2])
    xyz, err = tri(a, b, q[:, :, :2], r[:, :, :2])
    return xyz, err, q, r


def collect(i):
    t = lin(i)
    cams = topo(np.array(load(D / "bundle.json")))
    s, re, z = solve(i, t, cams=cams, twice=False)
    np.savez(D / f"barB{i:02d}", t=t, s=s, res=re, w=getw(z))
    x, e, q, r = raw(i, cams, t, False)
    lengths = np.stack(
        [
            norm(x[:, a] - x[:, b])
            for a, b in [
                (5, 6),
                (11, 12),
                (5, 11),
                (6, 12),
                (11, 13),
                (12, 14),
                (13, 15),
                (14, 16),
                (5, 7),
                (6, 8),
                (7, 9),
                (8, 10),
            ]
        ],
        1,
    )
    low = s[:, 1] < np.percentile(s[:, 1], 20)
    high = s[:, 1] > np.percentile(s[:, 1], 72)
    spatial = np.column_stack(
        (
            x[:, 5:7].mean(1)[:, 1],
            x[:, 11:13].mean(1)[:, 1],
            x[:, 13:15].mean(1)[:, 1],
            x[:, 15:17].mean(1)[:, 1],
            norm(x[:, 5:7].mean(1) - x[:, 11:13].mean(1)),
        )
    )
    print(
        i,
        "raw",
        np.median(lengths, 0).round(3),
        "diff",
        round(np.median(e[:, 5:17]) * 1000, 1),
        "top",
        np.median(spatial[high], 0).round(3),
        "bot",
        np.median(spatial[low], 0).round(3),
        "bar",
        np.percentile(s[:, 4], [5, 95]).round(3),
        "check",
        np.percentile(norm(re[:, 4:6]), [50, 90, 99]).round(1),
        flush=True,
    )


if __name__ == "__main__":
    with ProcessPoolExecutor(3) as pool:
        list(pool.map(collect, range(1, 16)))
