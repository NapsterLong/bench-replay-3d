"""Cache upright JPEG frames; preserve exact presentation timestamps."""

from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np, os, json, subprocess as sp, sys

X = Path(os.environ["X"])
D = Path(os.environ["W"]) / "cache"


def prep(item):
    i, v = item
    src = X / ("视角" + str(v)) / (str(i) + ".mp4")
    prefix = f"{i:02d}-{v}"
    dest = D / (prefix + ".mjpeg")
    index = D / (prefix + "-index.npz")
    if dest.exists() and index.exists():
        return
    t = sp.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "packet=pts_time",
            "-of",
            "csv=p=0",
            src,
        ]
    )
    ts = np.sort([float(s.strip().split(b",")[0]) for s in t.splitlines() if s[:1].isdigit()])
    ix = np.arange(len(ts))[:: (2 if v == 1 else 1)]
    filters = (
        "select=not(mod(n\\,2))," if v == 1 else ""
    ) + "scale=720:1280:flags=lanczos,format=yuvj420p,settb=1/90000,setpts=N*3000"
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-y",
        "-threads",
        "2",
        "-i",
        src,
        "-an",
        "-filter_threads",
        "2",
        "-vf",
        filters,
        "-enc_time_base",
        "1/30",
        "-fps_mode",
        "passthrough",
        "-threads",
        "2",
        "-c:v",
        "mjpeg",
        "-q:v",
        "2",
        "-f",
        "mjpeg",
        dest,
    ]
    if sp.call(cmd[:5] + ["-hwaccel", "videotoolbox"] + cmd[5:]):
        sp.run(cmd, check=True)
    offs = [0]
    with dest.open("rb") as f:
        prev = b""
        pos = 0
        while True:
            buf = f.read(8 << 20)
            if not buf:
                break
            z = prev + buf
            i = 0
            while True:
                j = z.find(b"\xff\xd9", i)
                if j < 0:
                    break
                i = j + 2
                offs.append(pos - len(prev) + i)
            pos += len(buf)
            prev = z[-1:]
    if len(ix) + 1 != len(offs):
        t = sp.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "frame=best_effort_timestamp_time",
                "-of",
                "csv=p=0",
                src,
            ]
        )
        ts = np.array([float(s.strip().split(b",")[0]) for s in t.splitlines() if s[:1].isdigit()])
        ix = np.arange(len(ts))[:: (2 if v == 1 else 1)]
    assert len(offs) == len(ix) + 1, (prefix, len(ix), len(offs))
    np.savez(index, orig=ix, t=ts[ix], offs=offs)
    print(
        prefix,
        len(ix),
        "pts",
        ts[[0, -1]],
        "delta",
        np.percentile(np.diff(ts[ix]), [0, 100]).round(5),
        flush=True,
    )


if __name__ == "__main__":
    with ThreadPoolExecutor(3) as pool:
        list(
            pool.map(
                prep,
                [(i, v) for i in (3, 1, 11, 2, 12, 6, 14, 4, 5, 7, 8, 9, 10, 13, 15) for v in [1, 2]],
            )
        )
