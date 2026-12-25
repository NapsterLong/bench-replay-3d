"""Reproducible final and sensitivity fits for the selected movement windows."""

from ik import *
from metrics import channels, describe, bounds
from validate import validation
from experiment import checks
from copy import deepcopy
from motion import forward
from concurrent.futures import ProcessPoolExecutor


def config():
    return [
        "定稿",
        "机位偏移 -1 帧",
        "机位偏移 +1 帧",
        "手足链 -1 cm",
        "手足链 +1 cm",
        "另一关键点模型参与融合",
        "侧后方优先",
        "正面优先",
        "仅静态机位标定",
        "不做跨组校正",
    ]


def perturb(i, step, params):
    adj = deepcopy(params)
    lens = adj["people"][ident(i)]["lengths"]
    lens[5] += step * 0.5
    lens[6] += step * 0.5
    return build(i, variant=6, twice=True, arm=step, p=adj)


def fit(i):
    p = load(D / "lengths.json")
    if not (D / f"offset{i:02d}.npz").exists():
        raise RuntimeError("先运行初版约束求解和 bias.py，使用其他组估计投影偏差。")
    main = build(i, variant=6, twice=True, p=p)
    m = main
    t = m["t"]
    s = m["s"]
    frames = bounds(i, s, t)
    record = describe(channels(i, m["X"], s), frames)
    variants = [
        main,
        build(i, variant=6, twice=True, delta=-1 / 30, p=p),
        build(i, variant=6, twice=True, delta=1 / 30, p=p),
        perturb(i, -0.01, p),
        perturb(i, 0.01, p),
        build(i, variant=6, twice=2, p=p),
        build(i, variant=6, twice=True, p=p, anchor=1.0),
        build(i, variant=6, twice=True, p=p, anchor=-1.0),
        build(i, variant=6, twice=True, p=p, cams=unpack(np.array(load(D / "initial_calib.json")))[0]),
        build(i, variant=4, twice=True, p=p),
    ]
    for j, k in enumerate(variants):
        assert np.all(np.isfinite(k["X"]))
        assert len(t) == len(k["s"])
        assert np.min(np.diff(frames, axis=1)) > 0
    stats = checks(main)
    X = np.stack([a["X"] for a in variants])
    S = np.stack([a["s"] for a in variants])
    np.savez(D / f"variant{i:02d}", X=X, s=S, t=t, frames=frames)
    np.savez(D / f"final{i:02d}", **main, frames=frames)
    err = validation(main)
    print(
        i,
        "samples",
        len(t),
        "reps",
        len(record),
        "stability",
        np.round(stats, 2),
        "fit",
        round(np.median(err[:, 3]), 2),
        flush=True,
    )
    return err, stats


def all_sets():
    with ProcessPoolExecutor(int(os.getenv("WORKERS", "2"))) as pool:
        combined = list(pool.map(fit, range(1, 16)))
    err, stats = zip(*combined)
    np.savetxt(R / "final-compare.csv", np.vstack(err), delimiter=",", fmt="%.3f")
    np.savetxt(R / "final-metrics.csv", np.array(stats), delimiter=",", fmt="%.4f")


if __name__ == "__main__":
    if len(sys.argv) == 1:
        all_sets()
    else:
        for i in map(int, sys.argv[1:]):
            fit(i)
