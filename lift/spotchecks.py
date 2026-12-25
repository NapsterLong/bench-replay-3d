"""Post-fit verification on paired playback frames, isolated from all model inputs.

Collect unlabeled image crops, then freeze human annotations in notes. Only the
verification step reads final joint or bar positions. Unlike the development
checks, these samples straddle the bottom and cover the ascent late in a set.
"""

from base import W, N, R, D, OUT, code, load, dump, interp, key, mark, norm, sheet
from clips import crop
import numpy as np
import cv2
import sys


def paired(i, frame):
    cap = cv2.VideoCapture(str(OUT / "资源" / (code(i) + ".mp4")))
    cap.set(cv2.CAP_PROP_POS_FRAMES, int(frame))
    ok, raw = cap.read()
    assert ok and round(cap.get(cv2.CAP_PROP_POS_FRAMES)) == frame + 1
    cap.release()
    ans = []
    for k, src in enumerate(np.split(raw, 2, axis=1)):
        x, y, w, h = crop(i, k + 1)
        canvas = np.zeros((1280, 720, 3), np.uint8)
        canvas[y : y + h, x : x + w] = cv2.resize(src, (w, h), interpolation=cv2.INTER_AREA)
        ans.append(canvas)
    return ans


def grid(label, pic):
    img = pic.copy()
    for v in range(25, img.shape[0], 25):
        for u in range(25, img.shape[1], 25):
            col = (255, 236, 70) if u % 100 == 0 or v % 100 == 0 else (0, 144, 255)
            cv2.drawMarker(img, (u, v), col, cv2.MARKER_CROSS, 4, 1)
    cv2.rectangle(img, (0, 0), (img.shape[1] - 1, img.shape[0] - 1), (255, 255, 255), 1)
    return mark(img, label)


def windows(i, t):
    for v in [1, 2]:
        c = np.load(D / ("coarse" + key(i, v) + ".npz"))
        p = interp(c["t"], c["p"], t[v - 1])
        x, y = p[13, :2]
        if v == 2:
            x = 0.65 * x + 0.35 * p[7, 0]
            y = 0.6 * y + 0.4 * p[7, 1]
        yield (
            v,
            int(np.clip(round((x - 117) / 25) * 25, 0, 480)),
            int(np.clip(round((y - 160) / 25) * 25, 0, 960)),
        )
    if i >= 11:
        yield 2, 80, 380
    else:
        yield 2, (102 if i <= 2 else 25), 573


def collect():
    from rigid import lin

    dest = N / "spotframes.json"
    if dest.exists() or (N / "spotpoints.json").exists():
        raise ValueError("为防坐标错位，请在单独工作目录里重新选帧。")
    frames = {}
    for kind in ["bottom", "rise"]:
        group = []
        for i in range(1, 16):
            paired_t = np.load(D / f"pairs{i:02d}.npz")
            limits = np.load(D / f"final{i:02d}.npz")["frames"]
            idx = len(limits) // 2 if kind == "bottom" else len(limits) - 1
            a, b, e = map(int, limits[idx])
            # Deterministic times, without reading any fitted position.
            proposed = b if kind == "bottom" else b + round((e - b) * 0.39)
            prior = [load(N / f"grid{k}.json")[str(i)]["idx"] for k in [0, 1]]
            prior += [load(N / "holdviews.json")[str(i)]["frame"]]
            cal = lin(i)[9::23]
            choices = (
                [q for q in range(b - 6, b + 7) if q >= a and q < e - 1]
                if kind == "bottom"
                else range(b + 4, e - 1)
            )
            valid = [j for j in choices if np.min(np.abs(cal - paired_t["t"][j])) > 0.048]
            frame = min(valid, key=lambda j: (min(abs(j - z) for z in prior) < 3, abs(j - proposed)))
            t = paired_t["pts"][frame]
            imgs = paired(i, frame)
            rois = list(windows(i, t))
            label = kind + str(i)
            frames[label] = dict(i=i, kind=kind, num=idx + 1, f=frame, pts=t, rois=rois)
            group.append(
                np.hstack([grid(str(i), imgs[v - 1][y : y + 320, x : x + 240]) for v, x, y in rois])
            )
            if i % 5 == 0:
                sheet(group, kind + str(i // 5), 1)
                group = []
    dump(dest, frames)


def evaluate():
    from ik import bundlecams, pj
    from motion import camkey, forward
    from rigid import barpoints, shift
    from exporter import sheetcsv
    from collections import defaultdict

    groups = defaultdict(list)
    spec = load(N / "spotframes.json")
    cams = bundlecams()
    rows = []
    for kind in ["bottom", "rise"]:
        points = load(N / "spotpoints.json")[kind]
        assert len(points) == 15
        for i, observations in enumerate(points, 1):
            item = spec[kind + str(i)]
            m = np.load(D / f"final{i:02d}.npz")
            f = item["f"]
            s = m["s"][f]
            x = m["X"][f]
            t = m["t"][f]
            assert len(observations) == 4
            for k, obs in enumerate(observations):
                if obs is None:
                    continue
                assert 0 <= obs[0] < 240 and 0 <= obs[1] < 320
                v, x0, y0 = item["rois"][[0, 1, 1, 2][k]]
                label = ["左膝正面", "左膝侧后", "左肘侧后", "杠端侧后"][k]
                q = [x[8], x[8], x[2], barpoints(s, [1.1])[0]][k]
                p = forward(i, v, t + (v - 1) * shift(i), pj(cams[camkey(i, v)], q[None]))[0]
                observed = np.array(obs) + [x0, y0]
                err = round(float(norm(p - observed)), 2)
                groups[(kind, label)].append(err)
                rows.append(
                    [
                        i,
                        item["num"],
                        "低位附近" if kind == "bottom" else "起身",
                        f,
                        v,
                        round(item["pts"][v - 1], 6),
                        label,
                        *observed,
                        *np.round(p, 2),
                        err,
                    ]
                )
    sheetcsv(
        OUT / "方法/低位与起身抽查.csv",
        [
            [
                "编号",
                "重复",
                "时段",
                "帧号",
                "机位",
                "原片秒",
                "部位",
                "读点x",
                "读点y",
                "回投x",
                "回投y",
                "距离_px",
            ],
            *rows,
        ],
    )
    for k, v in sorted(groups.items()):
        print(k, len(v), np.percentile(v, [50, 90, 100]).round(2))


if __name__ == "__main__":
    if "collect" in sys.argv:
        collect()
    else:
        evaluate()
