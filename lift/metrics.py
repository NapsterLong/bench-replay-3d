"""Video-derived cues for loaded hinge and squat. No claims about measured muscle recruitment."""

from base import *
from ik import angle, dot
from scipy.ndimage import gaussian_filter1d as gf, median_filter
from scipy.signal import find_peaks


def bounds(i, s, t):
    y = gf(s[:, 1], 1.05)
    n = load(N / "sets.json")[str(i)][3]
    bots = find_peaks(-y, distance=57, prominence=0.235)[0]
    if len(bots) != n:
        raise ValueError((i, len(bots), n))
    limits = []
    for a, b in zip(np.r_[0, bots], np.r_[bots, len(t) - 1]):
        width = b - a
        sel = np.arange(a, b + 1)
        best = y[sel].max()
        top = sel[(y[sel] > best - 0.012) & (abs(np.gradient(y[sel])) < 0.005)]
        if len(top) == 0:
            top = sel[y[sel] > best - 0.007]
        k = top[len(top) // 2]
        # If a noisy rack-end transition creates gaps, keep the top that spans a movement.
        limits.append(int(k))
    limits[0] = 0
    limits[-1] = len(t) - 1
    result = np.array([(a, int(b), c) for a, b, c in zip(limits, bots, limits[1:])])
    assert np.min(result[:, 2] - result[:, 1]) >= 10 and np.min(result[:, 1] - result[:, 0]) >= 14
    return result


def channels(i, X, S):
    a, e, w, h, k, g, bar = (X[:, j : j + 2] for j in range(0, 14, 2))
    trunk = a.mean(1) - h.mean(1)
    flex = gf(180 - angle(a, h, k), 1, axis=0)
    knee = gf(180 - angle(h, k, g), 1, axis=0)
    lean = gf(np.degrees(np.arctan2(trunk[:, 2], trunk[:, 1])), 1)
    slope = np.degrees(np.arctan2(S[:, 3], np.hypot(1, S[:, 4])))
    zbar = lambda joints: S[:, None, 2] + S[:, None, 4] * (joints[..., 0] - S[:, None, 0])
    hipLever = zbar(h) - h[..., 2]
    kneeLever = zbar(k) - k[..., 2]
    # Measure the projected bar-to-leg reference at the same vertical level.
    frac = np.clip((S[:, 1, None] - g[..., 1]) / np.maximum(0.16, k[..., 1] - g[..., 1]), 0, 1)
    lower = g + frac[..., None] * (k - g)
    clearance = (zbar(lower) - lower[..., 2]) * 100
    # A short, estimated forefoot reference linked to shoe direction.
    theta = np.asarray(load(D / "lengths.json")["sets"][str(i)]["heading"])
    footz = g[:, :, 2] + 0.068 * np.cos(theta)
    balance = S[:, 2] - footz.mean(1)
    lat = 100 * (h[:, :, 0].mean(1) - g[:, :, 0].mean(1))
    barx = 100 * (S[:, 0] - g[:, :, 0].mean(1))
    front = 100 * (k[:, :, 0] - h[:, :, 0].mean(1, keepdims=True)) * np.array([1, -1])
    return dict(
        hip=flex,
        knee=knee,
        trunk=lean,
        slope=slope,
        H=100 * h.mean(1),
        height=S[:, 1] * 100,
        depth=(h[:, :, 1] - k[:, :, 1]).mean(1) * 100,
        clear=clearance,
        lat=lat,
        barx=barx,
        balance=balance * 100,
        front=front,
        leg=100 * np.mean(norm(k - h), 1),
        tibiaHeight=k[:, :, 1].mean(1) * 100,
        hipLever=hipLever,
        kneeLever=kneeLever,
        ankleLever=zbar(g) - g[..., 2],
    )


def span_low(y, b, l, r, threshold=1.5):
    j = k = int(b)
    while j > l and y[j - 1] <= y[b] + threshold:
        j -= 1
    while k < r and y[k + 1] <= y[b] + threshold:
        k += 1
    return j, k


def describe(c, limits):
    result = []
    y = c["height"]
    for l, b, r in limits:
        h = y[l] - y[b]
        up = y[r] - y[b]

        def value(key, t, w=2):
            return np.median(c[key][max(0, t - w) : t + w + 1], axis=0)

        def down(frac):
            return int(l + np.argmin(abs(y[l : b + 1] - (y[b] + h * (1 - frac)))))

        def rising(frac):
            return int(b + np.argmin(abs(y[b : r + 1] - (y[b] + up * frac))))

        first, last = span_low(y, b, l, r)
        drop = down(0.28)
        rise = rising(0.39)
        ids = np.arange(l, r + 1)
        incline = c["trunk"][b : rise + 1]
        dv = c["lat"][ids] - 0.5 * (value("lat", l) + value("lat", r))
        bx = c["barx"][ids] - 0.5 * (value("barx", l) + value("barx", r))
        hits = np.array([down(k) for k in np.linspace(0.23, 0.89, 25)])
        test = np.array([rising(1.0 - k) for k in np.linspace(0.23, 0.89, 25)])
        path = c["front"][hits] - c["front"][test]
        close = ids[(y[ids] - c["tibiaHeight"][ids]) < 1.5]
        if not len(close):
            close = np.array([b])
        values = dict(
            start=l,
            bottom=b,
            end=r,
            lo=first,
            hi=last,
            drop=drop,
            early=rise,
            down=(b - l) / 30,
            up=(r - b) / 30,
            span=h,
            lowTime=(last - first + 1) / 30,
            depth=value("depth", b),
            hip=value("hip", b),
            knee=value("knee", b),
            kneetravel=value("knee", b) - value("knee", drop),
            tr=value("trunk", b),
            tr0=value("trunk", l),
            back=value("H", l)[2] - value("H", b)[2],
            hipDelta=value("hip", b) - value("hip", l),
            kneeDelta=value("knee", b) - value("knee", l),
            trunkRise=max(0.0, np.max(incline) - value("trunk", b)),
            riseF=b + np.argmax(incline),
            hipratio=100 * (value("H", l)[2] - value("H", b)[2]) / value("leg", b),
            near=np.percentile(c["clear"][close], 90, axis=0),
            nearF=close[np.argmax(c["clear"][close].mean(1))],
            fnear=close[0],
            lnear=close[-1],
            stack=np.percentile(abs(c["balance"][ids]), 90),
            stackF=ids[np.argmax(abs(c["balance"][ids]))],
            drift=np.percentile(abs(dv), 92),
            driftF=ids[np.argmax(abs(dv))],
            direction=dv[np.argmax(abs(dv))],
            side=np.percentile(abs(bx), 93),
            sideF=ids[np.argmax(abs(bx))],
            level=np.percentile(abs(c["slope"][ids]), 90),
            tiltF=ids[np.argmax(abs(c["slope"][ids]))],
            path=np.percentile(path, 90, axis=0),
            pathF=test[np.argmax(path.max(1))],
            kneeGap=np.percentile(abs(c["knee"][ids, 0] - c["knee"][ids, 1]), 90),
        )
        result.append(values)
    ref = np.median([r["span"] for r in result])
    for row in result:
        row.update(ref=ref, rom=100 * abs(row["span"] / ref - 1))
    return result


if __name__ == "__main__":
    label = [
        "hipratio",
        "kneetravel",
        "near",
        "trunkRise",
        "drift",
        "level",
        "rom",
        "hip",
        "knee",
        "tr",
        "depth",
        "path",
        "stack",
        "lowTime",
    ]
    print(" ".join(label))
    allrows = [[], []]
    for i in range(1, 16):
        m = np.load(D / f"trial{i:02d}.npz")
        s = m["s"]
        t = m["t"]
        X = m["X"]
        a = describe(channels(i, X, s), bounds(i, s, t))
        mat = np.array(
            [
                [
                    np.mean(v[k]) if k in ["hip", "knee", "near", "kneetravel"] else np.max(v[k])
                    for k in label
                ]
                for v in a
            ]
        )
        print(i, len(a), np.round(np.median(mat, 0), 1).tolist())
        allrows[int(i >= 11)].extend(mat)
    for x in allrows:
        print(np.percentile(x, [5, 50, 85, 95], axis=0).round(1))
