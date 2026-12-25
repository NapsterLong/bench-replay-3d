"""Decode the renders and independently check the mapping back to image frames."""

from base import *
from clips import crop, check
import subprocess as sp
from concurrent.futures import ThreadPoolExecutor


def framecheck(i):
    id_ = code(i)
    targets = np.load(D / f"pairs{i:02d}.npz")
    n = len(targets["t"])
    web = W / "网页视频" / (id_ + ".mp4")
    size = 240 if i <= 10 else 288
    movie = sp.check_output(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-xerror",
            "-threads",
            "2",
            "-i",
            web,
            "-an",
            "-filter_threads",
            "1",
            "-vf",
            f"scale=360:{size}:flags=area,format=gray",
            "-f",
            "rawvideo",
            "pipe:1",
        ]
    )
    stream = np.frombuffer(movie, np.uint8).reshape(n, size, 360)
    out = []
    for v in (1, 2):
        vid = Video(i, v)
        u, w, width, h = crop(i, v)
        ex = targets["a" if v == 1 else "b"]
        indices = np.searchsorted(vid.orig, ex).clip(1, len(vid.orig) - 1)
        indices -= ex - vid.orig[indices - 1] < vid.orig[indices] - ex
        scores = []
        readings = []
        for j, ix in enumerate(indices):
            p = np.frombuffer(
                vid.buf,
                dtype="uint8",
                count=int(vid.offs[ix + 1] - vid.offs[ix]),
                offset=int(vid.offs[ix]),
            )
            im = cv2.imdecode(p, cv2.IMREAD_REDUCED_GRAYSCALE_2)[
                w // 2 : (w + h) // 2, u // 2 : (u + width) // 2
            ]
            del p
            cmp = cv2.resize(im, (180, size), interpolation=cv2.INTER_AREA)
            # Mid-box emphasis: alignment of moving structures versus the large static room.
            cmp = cmp[size // 5 : size * 9 // 10, 24:-24]
            c = lambda f: cv2.absdiff(
                cmp, stream[f, size // 5 : size * 9 // 10, (v - 1) * 180 + 24 : v * 180 - 24]
            ).mean()
            scores.append(c(j))
            if j >= 4 and j < n - 4 and ix > 0 and ex[j] == vid.orig[ix] and j % 4 == 0:
                motion = cv2.absdiff(stream[j - 2], stream[j + 2]).mean()
                if motion > 2.9:
                    vals = [c(j + r) for r in range(-3, 4)]
                    off = int(np.argmin(vals) - 3)
                    if abs(off) > 1:
                        print("retest", i, v, j, off, vals, flush=True)
                    readings.append(off)
        vid.close()
        out.append(
            [
                round(np.median(scores), 2),
                round(max(scores), 2),
                len(readings),
                int(np.sum(abs(np.array(readings)) > 1)),
            ]
        )
    print(i, "MAE median/max and active/check deviation >1 frame", out, flush=True)
    return out


if __name__ == "__main__":
    with ThreadPoolExecutor(2) as ex:
        summary = list(ex.map(framecheck, range(1, 16)))
    dump(R / "media.json", summary)
