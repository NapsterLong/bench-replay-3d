"""Estimate subject-specific segment parameters using both cameras and the known exercise order."""

from stats import raw, topo
from rigid import *


def bundlecams():
    return topo(np.array(load(D / "bundle.json")))


def camera_pair(i, cams):
    return [cams[camkey(i, v)] for v in [1, 2]]


def getgrip(i, cams, s, u):
    # Intersect the x coordinate of the wrists with the projected bar.
    # The hand center is displaced from the wrist. A small correction along
    # the forearm is used. Perspective and hand offset are solved iteratively.
    a = cams[camkey(i, 1)]
    q = u[:, 9:11, :2]
    el = u[:, 7:9, :2]
    p = q[..., 0] + np.clip((q[..., 0] - el[..., 0]) * (0.16 if i <= 10 else 0.17), -14, 14)
    w = np.broadcast_to([wrist_distance(i), -wrist_distance(i)], p.shape).copy()

    def pred(h):
        return pj(a, s[:, None, :3] + h[:, :, None] * axisbar(s)[:, None, :])[..., 0]

    for _ in range(4):
        v = pred(w)
        w += np.clip((p - v) * 0.001 / np.maximum(pred(w + 0.001) - v, 0.08), -0.038, 0.038)
    return w


def ranges(i):
    return load(N / "sets.json")[str(i)]


def ident(i):
    return "z" if i % 2 else "c"


def feet(x, i):
    a = x[:, 15:17, :]
    tip = x[:, [17, 20]] * 0.65 + x[:, [18, 21]] * 0.35
    heel = x[:, [19, 22], :]
    aa = np.median(a, 0)
    aa[:, 1] = np.clip(aa[:, 1], 0.083, 0.110)
    vec = tip - heel
    theta = np.arctan2(vec[..., 0], vec[..., 2])
    h = np.clip(np.median(theta, axis=0), [-0.2, -1.14], [1.14, 0.2])
    return aa, h


def one(i, cams):
    m = np.load(D / f"barB{i:02d}.npz")
    s = m["s"]
    t = m["t"]
    x, e, q, r = raw(i, cams, t, False)
    hi = s[:, 1] > np.percentile(s[:, 1], 55)
    dt = getgrip(i, cams, s, q)
    hand = np.median(dt, axis=0)
    aa, heading = feet(x, i)
    hip = x[:, 11:13].mean(1)
    shoulder = x[:, 5:7].mean(1)
    elbow = x[:, 7:9]
    knee = x[:, 13:15]
    # Sizes from robust, repeated measurements, then shrink to broad height-based priors.
    z = np.stack(
        [
            norm(x[:, 5] - x[:, 6]),
            norm(x[:, 11] - x[:, 12]),
            norm(shoulder - hip),
            np.mean(norm(elbow - x[:, 5:7]), axis=1),
            np.mean(norm(elbow - x[:, 9:11]), axis=1),
            np.mean(norm(knee - x[:, 11:13]), axis=1),
            np.mean(norm(knee - x[:, 15:17]), axis=1),
        ],
        axis=1,
    )
    size = np.median(z, axis=0)
    size[2] = np.median(z[hi, 2])
    reach = np.median(norm(x[:, 5:7] - barpoints(s, hand)))
    print(
        i,
        "grip",
        hand.round(3),
        "std",
        np.std(np.clip(dt, -0.49, 0.49), 0).round(2),
        "angle",
        np.degrees(heading).round(1),
        "reach",
        round(reach, 3),
    )
    return dict(
        size=size,
        L=reach,
        foot=aa,
        heading=heading,
        grip=hand,
        handvar=np.median(abs(dt - hand), axis=0),
    )


def main():
    cams = bundlecams()
    param = load(N / "people.json")
    sets = {str(i): one(i, cams) for i in range(1, 16)}
    for code in "zc":
        hh = param[code]["height"]
        cases = [v for k, v in sets.items() if ident(int(k)) == code]
        dl = [v for k, v in sets.items() if ident(int(k)) == code and int(k) <= 10]
        med = np.median([v["size"] for v in cases], axis=0)
        h, w, b, u, l, a, c = med
        h = h * 0.8 + hh * 0.209 * 0.2
        w = w * 0.62 + hh * 0.134 * 0.38
        u, l = np.median([v["size"][3:5] for v in dl], axis=0)
        b = b * 0.84 + hh * 0.295 * 0.16
        reach = np.median([v["L"] for v in dl]) + 0.012
        u = reach * 0.479
        a = a * 0.8 + hh * 0.234 * 0.2
        c = c * 0.8 + hh * 0.224 * 0.2
        size = [h, w, b, u, reach - u, a, c]
        print(code, "raw", med.round(4), "lens", np.round(size, 4))
        param[code]["lengths"] = size
    dump(D / "lengths.json", dict(people=param, sets=sets))


if __name__ == "__main__":
    main()
