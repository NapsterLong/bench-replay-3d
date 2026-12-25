from ik import *
from motion import forward
from scipy.signal import find_peaks


def frames(i, prefix="trial", count=3):
    model = np.load(D / f"{prefix}{i:02d}.npz")
    t = model["t"]
    S = model["s"]
    X = model["X"]
    cams = bundlecams()
    ranges = find_peaks(-S[:, 1], distance=60, prominence=0.20)[0]
    ids = [13, ranges[1], ranges[-1] - 21][:count]
    pts = np.concatenate([X, barpoints(S, [1.1, 0.0, -1.1])], 1)
    tmp = []
    for j in ids:
        row = []
        for v in (1, 2):
            cam = cams[camkey(i, v)]
            vid = Video(i, v)
            time = t[j] + (v - 1) * shift(i)
            im = vid.at(time)
            p = forward(i, v, time, pj(cam, pts[j]))
            p = np.rint(p).astype(int)
            c = [(108, 239, 39), (31, 150, 252)]
            for k in (0, 1):
                g = c[k]
                for z in [[k, k + 2, k + 4, k + 12], [k, k + 6, k + 8, k + 10]]:
                    cv2.polylines(im, [p[z]], False, g, 2, 16)
            cv2.polylines(im, [p[[15, 16, 17]]], False, (210, 78, 197), 1, 16)
            cv2.polylines(im, [p[[0, 1]]], False, (255, 250, 190), 1, 16)
            cv2.polylines(im, [p[[6, 7]]], False, (255, 250, 190), 1, 16)
            for k in range(15):
                cv2.circle(im, p[k], 4, c[k % 2] if k < 14 else (200, 0, 0), -1, 16)
            if v == 1:
                im = im[200:] if i >= 11 else im[350:1090, 0:642]
            else:
                im = im[250:910, 76:660] if i <= 10 else im[280:871, 113:626]
            row.append(mark(cv2.resize(im, (365, 445), interpolation=cv2.INTER_AREA), f"{i}.{j}  V{v}"))
            vid.close()
        tmp.append(np.hstack(row))
    sheet(tmp, f"{prefix}check{i}", 1)


if __name__ == "__main__":
    for i in sys.argv[1:]:
        frames(int(i), os.getenv("WHICH", "trial"))
