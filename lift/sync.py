"""Estimate independent clock offsets, checking residual slope in short windows."""

import numpy as np
from scipy import signal
from pathlib import Path
import os, json

D = Path(os.environ["W"]) / "cache"


def track(i, v):
    x = np.fromfile(D / f"{i:02d}-{v}.pcm", np.float32)
    return signal.sosfilt(signal.butter(4, [320, 6000], btype="bandpass", fs=24000, output="sos"), x)


def delay(a, b):
    n = 1 << (len(a) + len(b) - 1).bit_length()
    f = np.fft.rfft(a, n) * np.fft.rfft(b, n).conj()
    c = np.fft.irfft(f / (abs(f) + 1e-6))
    j = np.argmax(abs(c))
    return (j if j < n / 2 else j - n) / 24000, abs(c[j])


def estimate(i):
    a, b = track(i, 1), track(i, 2)
    d, pk = delay(b, a)
    r = []
    for t in np.arange(3, len(a) / 24000 - 2, 3):
        j = round(t * 24000)
        k = round((t + d) * 24000)
        if k < 50000 or k + 50000 > len(b):
            continue
        dv, v = delay(b[k - 48000 : k + 48000], a[j - 48000 : j + 48000])
        if abs(dv) < 0.13 and v > 0.008:
            r.append([float(t), float(dv + d), float(v)])
    r = np.array(r)
    if len(r) >= 3:
        sel = abs(r[:, 1] - np.median(r[:, 1])) < 0.014
        r = r[sel]
        slope, off = np.polyfit(r[:, 0], r[:, 1], 1, w=np.sqrt(np.minimum(r[:, 2], 0.13)))
        err = r[:, 1] - (r[:, 0] * slope + off)
        print(
            i,
            round(d, 4),
            round(pk, 4),
            len(r),
            f"skew {slope * 1000:.4f}",
            "offset",
            round(off, 5),
            "res-ms",
            np.round(np.percentile(abs(err), [50, 90]) * 1e3, 2),
        )
        return dict(dt=float(off), slope=float(slope), quality=r.tolist())
    print(i, round(d, 4), pk, "no match")
    return dict(dt=d, slope=0.0)


if __name__ == "__main__":
    data = {str(i): estimate(i) for i in range(1, 16)}
    (D / "sync.json").write_text(json.dumps(data))
