from coarse import *
from scipy.ndimage import gaussian_filter1d, median_filter


def choose_rois(i, v):
    k = key(i, v)
    cap = Video(i, v)
    m = np.load(D / f"coarse{k}.npz")
    p = m["p"]
    t = m["t"]
    l, r, d = load(N / "capture.json")[str(i)]
    l += (v - 1) * d
    r += (v - 1) * d
    ix = np.where((cap.t >= l - 0.33) & (cap.t < r + 0.33))[0]
    stance = (t > l + 7) & (t < r - 3)
    an = np.median(p[stance, 15:17, :2], axis=0)
    x0 = float(np.mean(an[:, 0]))
    bottom = np.median(an[:, 1])
    if v == 1:
        bottom = np.clip(bottom, 920, 1000) if i < 11 else np.clip(bottom, 1130, 1220)
        if i == 14:
            bottom = 1180
        x0 = np.clip(x0, 265, 365)
        if i >= 11:
            x0 = np.clip(np.median(p[stance, 11:13, 0]), 286, 391)
        top = np.percentile(p[:, [0, 1, 2, 3, 4, 5, 6], 1], 20, axis=1)
        top = np.clip(top, 320, 668) if i < 11 else np.clip(top, 197, 770)
        hmin, hmax = (520, 755) if i < 11 else (853, 1280)
        head = 89 if i < 11 else 148
        ceil = 103 if i < 11 else 142
        xx = np.clip((p[:, 11, 0] + p[:, 12, 0]) / 2, x0 - 50, x0 + 50) * 0.55 + x0 * 0.45
    else:
        bottom = np.clip(bottom, 805, 840) if i < 11 else np.clip(bottom, 765, 800)
        x0 = np.clip(x0, 358, 455)
        top = np.percentile(p[:, [0, 1, 2, 3, 4, 5, 6], 1], 20, axis=1)
        top = np.clip(top, 330, 627) if i < 11 else np.clip(top, 312, 578)
        hmin, hmax = (465, 650) if i < 11 else (377, 556)
        head = 66
        ceil = 85
        # Side view is from behind. Keep the lifter centered even when a spotter comes in.
        if i >= 11:
            xx = np.clip(p[:, 11:13, 0].mean(1), 315, 430) - 22
        else:
            xx = np.clip(p[:, 11:13, 0].mean(1) * 0.6 + p[:, 5:7, 0].mean(1) * 0.4, 270, 475) - 23
    box = bottom + ceil - top + head
    hh = np.clip(box, hmin, hmax)
    cy = np.minimum(bottom + ceil - hh / 2, (top - head + bottom + ceil) / 2 + 25)
    rois = np.stack([xx, cy, hh * 0.743, hh], 1)
    rois = gaussian_filter1d(median_filter(rois, (3, 1)), 0.67, axis=0)
    return cap, ix, interp(t, rois, cap.t[ix])


def run(pair, passno=0):
    i, v = pair
    k = key(i, v)
    dest = D / f"pose{passno}-{k}.npz"
    if dest.is_file():
        return
    cap, ids, r = choose_rois(i, v)
    if passno == 1:
        r[:, 2:] *= 1.065
        r[:, 0] += 16 if v == 1 else -12
    if passno == 2:
        r[:, 2:] *= 0.93
        r[:, 0] -= 8
    order = np.arange(len(ids))
    if passno == 1:
        order = order[1::2]
    if passno == 2:
        order = order[0::3]
    ids, r = ids[order], r[order]
    print("start", passno, k, len(ids), np.round(np.median(r, axis=0), 1), flush=True)
    begin = time.time()
    pred = [infer(cap.get(j), box, passno == 1) for j, box in zip(ids, r)]
    np.savez(dest, t=cap.t[ids], p=pred, ix=ids, roi=r)
    print(
        "done",
        k,
        len(ids),
        round(time.time() - begin, 1),
        np.round(np.percentile(np.array(pred)[:, 5:17, 2], [10, 50, 90]), 1),
        flush=True,
    )
    cap.close()


if __name__ == "__main__":
    init()
    ii = (
        [int(i) for i in sys.argv[1:]]
        if len(sys.argv) > 1
        else [3, 11, 1, 2, 5, 12, 14, 6, 7, 8, 9, 10, 4, 13, 15]
    )
    for passno in range(int(os.environ.get("FIRST", 0)), int(os.environ.get("LAST", 1))):
        for i in ii:
            for v in (1, 2):
                run((i, v), passno)
