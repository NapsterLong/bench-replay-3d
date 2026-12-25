"""Metric, Y-up camera calibration, fixed scene landmarks plus moving bar bundle."""

from base import *
from scipy.optimize import least_squares
from scipy.sparse import lil_matrix


def axes(cam):
    a, b, c = cam[1:4]
    C, S = np.cos(a), np.sin(a)
    w, h = np.cos(b), np.sin(b)
    z = np.array([-S * w, -h, -C * w])
    u = np.array([C, 0.0, -S])
    v = np.cross(z, u)
    return np.array([u * np.cos(c) - v * np.sin(c), u * np.sin(c) + v * np.cos(c), z])


def pj(cam, world):
    q = (np.asarray(world) - cam[4:7]) @ axes(cam).T
    p = q[..., :2] * cam[0] / np.maximum(q[..., 2:], 0.12)
    r2 = np.sum(p * p, axis=-1, keepdims=True) / 640**2
    return np.array([360, 640]) + p * (1 + cam[7] * r2 + cam[8] * r2 * r2)


def undistort(cam, xy):
    x = np.asarray(xy) - [360.0, 640.0]
    z = x
    for n in range(4):
        r2 = np.sum(z * z, axis=-1, keepdims=True) / 640**2
        z = x / (1 + cam[7] * r2 + cam[8] * r2 * r2)
    return z


def ray(cam, xy):
    q = undistort(cam, xy) / cam[0]
    return np.concatenate([q, np.ones_like(q[..., :1])], -1) @ axes(cam)


def ground(cam, xy, y=0):
    r = ray(cam, xy)
    c = cam[4:7]
    return c + (np.asarray(y) - c[1])[..., None] * r / r[..., 1:2]


def tri(c1, c2, p1, p2):
    a, b = unit(ray(c1, p1)), unit(ray(c2, p2))
    z = c2[4:7] - c1[4:7]
    dot = np.sum(a * b, -1, keepdims=True)
    u = (z * a).sum(-1, keepdims=True)
    v = (z * b).sum(-1, keepdims=True)
    da = (u - dot * v) / (1 - dot**2)
    db = (dot * u - v) / (1 - dot**2)
    A = c1[4:7] + da * a
    B = c2[4:7] + db * b
    return (A + B) / 2, norm(A - B)


def axisbar(s):
    return unit(np.concatenate((np.ones(s.shape[:-1] + (1,)), s[..., 3:5]), -1))


def barpoints(s, k):
    s = np.asarray(s)
    return s[..., :3][..., None, :] + axisbar(s)[..., None, :] * np.asarray(k)[..., None]


camnames = ["A", "U", "B", "C", "D"]


def camera_label(i, v, t=None):
    if v == 1:
        return "A" if i < 13 else "U"
    if i == 1 or i == 2 and t is not None and t < 24.4:
        return "D"
    if i >= 11:
        return "C"
    return "B"


def init():
    sc = load(N / "scene.json")
    c0 = np.concatenate([sc[k]["init"] for k in camnames])
    bars = np.concatenate([d["params"] for d in sc["bar"].values()])
    return np.r_[c0, sc["props"], bars]


def unpack(params):
    return (
        {k: params[j * 9 : j * 9 + 9] for j, k in enumerate(camnames)},
        params[45:48],
        params[48:63].reshape(-1, 5),
    )


def residuals(sc, params, diag=False):
    cams, (w, l, side), rods = unpack(params)
    out = []
    wood = np.array([[-w / 2, 0.0, 0.0], [w / 2, 0.0, 0.0], [w / 2, 0.0, l], [-w / 2, 0.0, l]])
    corners = np.array([[-side, 0.003, -0.025], [side, 0.003, -0.025]])
    for k, c in cams.items():
        a = sc[k]
        u = np.array(a["wood"])
        p0 = pj(c, wood)
        out.extend(((p0 - u[:, :2]) / u[:, 2:]).ravel())
        q = np.array(a["corner"])
        if len(q):
            out.extend(((pj(c, corners) - q[:, :2]) / q[:, 2:]).ravel())
        axes_i = axes(c)
        rr = []
        for j, t in enumerate(["x", "y", "z"]):
            lines = np.array(a[t])
            uv = undistort(c, lines[:, :4].reshape(-1, 2, 2))
            vec = axes_i[:, j]
            d = unit(c[0] * vec[:2] - vec[2] * uv.mean(1))
            diff = uv[:, 1] - uv[:, 0]
            dist = diff[:, 0] * d[:, 1] - diff[:, 1] * d[:, 0]
            out.extend(dist / lines[:, 4])
            rr += dist.round(1).tolist()
        out.extend([(c[0] - 635) / 108, c[7] / 0.04, c[8] / 0.030])
        if diag:
            print(
                k,
                "cam",
                c.round(4),
                "floor",
                (p0 - u[:, :2]).round(1).ravel(),
                "lines",
                rr,
                "corner",
                (pj(c, corners) - q[:, :2]).round(1).ravel() if len(q) else "",
            )
    for a, b in [("A", "U"), ("B", "D"), ("B", "C")]:
        c, d = cams[a], cams[b]
        out.extend([(c[0] - d[0]) / 6, (c[7] - d[7]) / 0.007, (c[8] - d[8]) / 0.005])
    out.extend([(w - 1.08) / 0.14, (l - 1.18) / 0.15, (side - 1.16) / 0.12])
    for rod, (name, item) in zip(rods, sc["bar"].items()):
        out.extend(rod[3:] / [0.005, 0.028])
        for k, meas in item.items():
            if k == "params":
                continue
            data = np.array(meas)
            p = pj(cams[k], barpoints(rod, data[:, 0]))
            out.extend(((p - data[:, 1:3]) / data[:, 3:]).ravel())
            if diag:
                print(name, k, "bar", rod.round(3), "diff", np.round((p - data[:, 1:3]), 1).ravel())
    return np.array(out)


def fit():
    sc = load(N / "scene.json")
    if sc["A"]["z"][-1][0] == 27:
        sc["A"]["z"].pop()
    res = least_squares(
        lambda p: residuals(sc, p), init(), loss="soft_l1", f_scale=1.7, x_scale="jac", max_nfev=250
    )
    print(res.cost, res.nfev, res.x[45:48])
    residuals(sc, res.x, True)
    dump(D / "initial_calib.json", res.x)


if __name__ == "__main__":
    fit()
