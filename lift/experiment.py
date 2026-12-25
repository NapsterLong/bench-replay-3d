"""Compare joint fitting and calibration on frozen image checks."""

from validate import *
from concurrent.futures import ProcessPoolExecutor


def run(i):
    t = lin(i)
    p = load(D / "lengths.json")
    packs = []
    for name, twice, v in [
        ("both", True, 0),
        ("fusion", 2, 3),
        ("second", 3, 3),
        ("soft", True, 3),
        ("center", 2, 4),
    ]:
        m = build(i, variant=v, twice=twice, p=p)
        if name in ("fusion", "soft", "center", "both"):
            np.savez(D / f"{name}{i:02d}.npz", **m)
        errors = validation(m)
        stats = checks(m)
        packs.append((name, errors, stats))
    print(i, flush=True)
    return packs


def checks(m):
    x = m["X"]
    s = m["s"]
    j = np.concatenate([norm(x[:, 6:8] - x[:, 8:10]), norm(x[:, 8:10] - x[:, 10:12])], 1)
    lengths = np.median(j, 0)
    cv = np.median(np.std(j, axis=0) / lengths) * 100.0
    raw = m["tri"]
    o = np.concatenate([norm(raw[:, 11:13] - raw[:, 13:15]), norm(raw[:, 13:15] - raw[:, 15:17])], 1)
    c0 = np.median(np.std(o, 0) / np.median(o, 0)) * 100.0
    aa = 180 - angle(x[:, 6:8], x[:, 8:10], x[:, 10:12])
    hover = np.ptp(np.percentile(x[:, 10:12], (5, 95), axis=0), axis=0)
    return np.r_[
        c0,
        cv,
        np.percentile(abs(np.diff(aa, 2, axis=0)), 95),
        np.max(abs(np.diff(aa, axis=0))),
        np.mean(hover) * 1000.0,
    ]


def report(res):
    for j, (name, *other) in enumerate(res[0]):
        err = np.vstack([x[j][1] for x in res])
        sc = np.array([x[j][2] for x in res])
        print(name, np.median(sc, axis=0).round(2), "summary")
        printstats(err)
        np.savetxt(R / f"{name}-compare.csv", err, delimiter=",", fmt="%.3f")
        np.savetxt(R / f"{name}-metrics.csv", sc, delimiter=",", fmt="%.4f")


if __name__ == "__main__":
    order = list(map(int, sys.argv[1:])) or list(range(1, 16))
    with ProcessPoolExecutor(2) as pool:
        report(list(pool.map(run, order)))
