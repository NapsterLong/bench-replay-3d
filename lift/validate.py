from ik import *
from motion import forward


def xyz(m, method):
    if method == "triangulation":
        return m["tri"][:, [14, 13, 13, 7]]
    return m["X"][:, [9, 8, 8, 2]]


def validation(m, method="final", sets=(0, 1), calibrated=True):
    i = int(m["i"])
    cameras = bundlecams() if calibrated else unpack(np.array(load(D / "initial_calib.json")))[0]
    sides = camera_pair(i, cameras)
    ret = []
    for group in sets:
        grid = load(N / f"grid{group}.json")[str(i)]
        refs = load(N / f"manual{group}.json")[i - 1]
        f = grid["idx"]
        p = interp(m["t"], xyz(m, method), grid["t"][0])
        rod = interp(m["t"], m["s"], grid["t"][0])
        p = np.concatenate([p, barpoints(rod, [1.10, -0.677])], 0)
        for j, ((v, x0, y0), pt) in enumerate(zip(grid["roi"], refs)):
            if pt is None:
                continue
            uv = forward(i, v, grid["t"][v - 1], pj(sides[v - 1], p[[j]]))[0]
            delta = uv - pt - [x0, y0]
            ret.append(
                [
                    i,
                    group,
                    j,
                    round(norm(delta), 2),
                    *delta.round(2),
                    *(np.array(pt) + [x0, y0]),
                    *uv.round(2),
                ]
            )
    return np.array(ret)


def printstats(z):
    for label, test in [
        ("front", z[:, 2] <= 1),
        ("side", z[:, 2] == 2),
        ("elbow", z[:, 2] == 3),
        ("cap", z[:, 2] == 4),
        ("far", z[:, 2] == 5),
    ]:
        y = z[test]
        print(
            label,
            len(y),
            "median,P90,max",
            np.percentile(y[:, 3], [50, 90, 100]).round(1),
            "bias",
            np.median(y[:, 4:6], axis=0).round(1),
            "worst",
            y[:, 0][y[:, 3].argmax()],
        )


def main():
    for mode in ["triangulation", "trial", *sys.argv[1:]]:
        prefix = "trial" if mode == "triangulation" else mode
        out = np.vstack([validation(np.load(D / f"{prefix}{i:02d}.npz"), mode) for i in range(1, 16)])
        print(mode)
        printstats(out)
        np.savetxt(R / f"{mode}-compare.csv", out, fmt="%.2f", delimiter=",")


if __name__ == "__main__":
    main()
