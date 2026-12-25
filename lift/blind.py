"""Fresh post-selection check. Keep these coordinates out of fitting and scoring."""

from base import *
from rigid import shift


def collect():
    grids = {}
    images = []
    for i in range(1, 16):
        k = code(i)
        m = np.load(D / f"final{i:02d}.npz")
        a, b, r = m["frames"][0]
        frame = int(a + 0.71 * (b - a))
        old = np.array([load(N / f"grid{j}.json")[str(i)]["idx"] for j in [0, 1]])
        if np.min(abs(old - frame)) < 16:
            frame = int(a + 0.48 * (b - a))
        while (frame - 9) % 23 in [0, 1, 22]:
            frame -= 1
        t = m["t"][frame]
        # Crop windows based on rough, low-rate human detections and the expected camera location.
        choices = []
        for v in [1, 2]:
            tt = t + (v - 1) * shift(i)
            src = Video(i, v)
            im = src.at(tt)
            src.close()
            coarse = np.load(D / ("coarse" + key(i, v) + ".npz"))
            p = interp(coarse["t"], coarse["p"], tt)
            cx, cy = p[13, :2]
            if v == 2:
                cy = 0.6 * cy + 0.4 * p[7, 1]
                cx = 0.65 * cx + 0.35 * p[7, 0]
            cx = int(np.clip(25 * round((cx - 109) / 25), 0, 490))
            cy = int(np.clip(25 * round((cy - 158) / 25), 0, 980))
            choices.append([v, cx, cy, im[cy : cy + 300, cx : cx + 230]])
        side = Video(i, 2)
        im = side.at(t + shift(i))
        side.close()
        if i >= 11:
            cx, cy = 62, 383
        else:
            cx, cy = (118 if i <= 2 else 24), 588
        choices.append([2, cx, cy, im[cy : cy + 300, cx : cx + 230]])
        pics = []
        for j, (_, x, y, q) in enumerate(choices):
            q = q.copy()
            for h in range(25, 300, 25):
                for v in range(25, 230, 25):
                    col = (235, 185, 5) if h % 100 == 0 or v % 100 == 0 else (0, 156, 255)
                    cv2.drawMarker(q, (v, h), col, 0, 4, 1)
            cv2.rectangle(q, (0, 0), (229, 299), (255, 255, 255))
            pics.append(mark(q, str(i)))
        images.append(np.hstack(pics))
        grids[i] = dict(frame=frame, t=t, rois=[r[:3] for r in choices])
        if i % 5 == 0:
            sheet(images, "hold" + str(i // 5), 1)
            images = []
    dump(N / "holdviews.json", grids)


def test():
    from ik import bundlecams, pj
    from motion import camkey, forward

    spec = load(N / "holdviews.json")
    notes = load(N / "holdpoints.json")
    cams = bundlecams()
    out = []
    for i in range(1, 16):
        z = spec[str(i)]
        f = z["frame"]
        t = z["t"]
        m = np.load(D / f"final{i:02d}.npz")
        x = m["X"][f]
        s = m["s"][f]
        from rigid import barpoints

        for j, (mark_, part, k) in enumerate(
            zip(notes[i - 1], ["左膝正面", "左膝侧后", "左肘侧后", "杠端侧后"], [0, 1, 1, 2])
        ):
            if mark_ is None:
                continue
            v, x0, y0 = z["rois"][k]
            q = (x[8], x[8], x[2], barpoints(s, [1.1])[0])[j]
            p = forward(i, v, t + (v - 1) * shift(i), pj(cams[camkey(i, v)], q[None]))[0]
            observed = np.array(mark_) + [x0, y0]
            out.append([i, f, v, part, *observed, *np.round(p, 2), round(float(norm(p - observed)), 2)])
    from exporter import sheetcsv

    sheetcsv(
        OUT / "方法/独立抽查.csv",
        [
            [
                "编号",
                "帧号",
                "机位",
                "部位",
                "人工横坐标",
                "人工纵坐标",
                "回投横坐标",
                "回投纵坐标",
                "距离_px",
            ],
            *out,
        ],
    )
    for k in [0, 1, 2, 3]:
        label = ["左膝正面", "左膝侧后", "左肘侧后", "杠端侧后"][k]
        e = [r[-1] for r in out if r[3] == label]
        print(label, len(e), np.percentile(e, [50, 90, 100]).round(2), flush=True)


if __name__ == "__main__":
    if "collect" in sys.argv:
        collect()
    else:
        test()
