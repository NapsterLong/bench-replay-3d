"""File layout, upright image decode and geometry primitives for two-view lifts."""

from pathlib import Path
import os, json, sys, mmap
import numpy as np
import cv2

cv2.setNumThreads(1)
W = Path(os.environ["W"])
D = W / "cache"
R = W / "review"
N = W / "notes"
OUT = W / "交付"
C = Path(__file__).resolve().parents[1]


def load(p):
    return json.loads(Path(p).read_text())


def dump(p, obj):
    Path(p).write_text(
        json.dumps(
            obj,
            default=lambda x: x.tolist() if hasattr(x, "tolist") else str(x),
            ensure_ascii=False,
            allow_nan=False,
            separators=(",", ":"),
        )
    )


def key(i, v):
    return f"{i:02d}-{v}"


def exercise(i):
    return "deadlift" if i < 11 else "squat"


def code(i):
    return (
        ("d" if i <= 10 else "s")
        + ("z" if i % 2 else "c")
        + str((i + 1) // 2 if i <= 10 else (i - 9) // 2)
    )


def off(i, t):
    r = load(D / "sync.json")[str(i)]
    return r["dt"] + r["slope"] * t


class Video:
    def __init__(self, i, v):
        self.i = i
        self.v = v
        self.key = key(i, v)
        m = np.load(D / (self.key + "-index.npz"))
        self.t = m["t"]
        self.orig = m["orig"]
        self.offs = m["offs"]
        self.n = len(self.t)
        self.src = (D / (self.key + ".mjpeg")).open("rb")
        self.buf = mmap.mmap(self.src.fileno(), 0, access=mmap.ACCESS_READ)

    def ind(self, t):
        return int(np.abs(self.t - t).argmin())

    def get(self, j, gray=False):
        j = int(np.clip(j, 0, self.n - 1))
        a = np.frombuffer(
            self.buf,
            dtype=np.uint8,
            count=int(self.offs[j + 1] - self.offs[j]),
            offset=int(self.offs[j]),
        )
        return cv2.imdecode(a, 0 if gray else 1)

    def at(self, t, gray=False):
        return self.get(self.ind(t), gray)

    def close(self):
        self.buf.close()
        self.src.close()


def norm(x):
    return np.linalg.norm(x, axis=-1)


def unit(x):
    return x / np.maximum(norm(x)[..., None], 1e-9)


def interp(t, x, t1):
    t = np.array(t)
    t1 = np.array(t1)
    j = np.clip(np.searchsorted(t, t1), 1, len(t) - 1)
    w = np.clip((t1 - t[j - 1]) / (t[j] - t[j - 1]), 0, 1)
    return x[j - 1] + (x[j] - x[j - 1]) * w.reshape(w.shape + (1,) * (x.ndim - 1))


def mark(im, text, x=6, y=22):
    cv2.putText(im, str(text), (x, y), 0, 0.56, (0, 0, 0), 3, 16)
    cv2.putText(im, str(text), (x, y), 0, 0.56, (0, 240, 255), 1, 16)
    return im


def sheet(images, name, n=4):
    h = max(x.shape[0] for x in images)
    w = max(x.shape[1] for x in images)
    grid = np.zeros((h * ((len(images) + n - 1) // n), w * n, 3), np.uint8)
    for j, x in enumerate(images):
        a = (j // n) * h
        b = (j % n) * w
        grid[a : a + x.shape[0], b : b + x.shape[1]] = x
    cv2.imwrite(str(R / (name + ".jpg")), grid, [cv2.IMWRITE_JPEG_QUALITY, 95])
