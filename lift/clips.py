"""Pair nearest presentation timestamps and encode synchronized, stripped, silent MP4s."""

from base import *
from rigid import nativegrid, shift
import subprocess as sp
from concurrent.futures import ThreadPoolExecutor


def crop(i, v):
    if i < 11:
        if v == 1:
            return [0, 200, 720, 960]
        if i == 1:
            return [72, 168, 624, 832]
        if i == 2:
            return [48, 160, 648, 864]
        return [32, 188, 624, 832]
    if v == 1:
        return [0, 128, 720, 1152]
    return [84, 152, 540, 864]


def truepts(i, v):
    src = Path(os.environ["X"]) / f"视角{v}" / f"{i}.mp4"
    ts = sp.check_output(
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
    return np.sort([float(s.split(b",")[0]) for s in ts.splitlines() if s[:1].isdigit()])


def frameids(i):
    t, ib = nativegrid(i)
    a = truepts(i, 1)
    b = truepts(i, 2)
    ia = np.searchsorted(a, t).clip(1, len(a) - 1)
    ia -= t - a[ia - 1] < a[ia] - t
    assert np.all(np.diff(ia) > 0)
    d = a[ia] - (b[ib] - shift(i))
    assert np.max(abs(d)) < 0.009
    np.savez(D / f"pairs{i:02d}.npz", a=ia, b=ib, pts=np.stack([a[ia], b[ib]], 1), t=t, res=d)
    return ia, ib


def select(ids):
    start = 0
    tokens = []
    # Encoder has a regular 30Hz composition clock. Source frames are never interpolated.
    while start < len(ids):
        step = int(ids[start + 1] - ids[start]) if start + 1 < len(ids) else 1
        end = start
        while end + 1 < len(ids) and int(ids[end + 1] - ids[end]) == step:
            end += 1
        l, r = ids[start], ids[end]
        expr = f"between(n,{l},{r})"
        if step != 1:
            expr += f"*not(mod(n-{l},{step}))"
        tokens.append(expr)
        start = end + 1
    return "+".join(tokens)


def check(f, n):
    obj = json.loads(
        sp.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-count_frames",
                "-show_format",
                "-show_streams",
                "-of",
                "json",
                f,
            ]
        )
    )
    stream = obj["streams"][0]
    assert (
        len(obj["streams"]) == 1
        and int(stream["nb_read_frames"]) == n
        and stream["r_frame_rate"] == "30/1"
    )
    assert all(
        "location" not in str(tags.get("tags", {})).lower() for tags in [stream, obj["format"]]
    ), f


def emit(i):
    aa, bb = frameids(i)
    full = OUT / "资源" / (code(i) + ".mp4")
    web = W / "网页视频" / (code(i) + ".mp4")
    if full.exists() and web.exists():
        try:
            check(full, len(aa))
            check(web, len(aa))
            print(i, len(aa), "verified", flush=True)
            return
        except (AssertionError, sp.CalledProcessError):
            pass
    filters = []
    inputs = []
    for v, x in enumerate((aa, bb), 1):
        src = Path(os.environ["X"]) / f"视角{v}" / f"{i}.mp4"
        u, w, width, h = [int(e * 1.5) for e in crop(i, v)]
        outH = 960 if i < 11 else 1152
        inputs += ["-hwaccel", "videotoolbox", "-threads", "2", "-i", src]
        filters.append(
            f"[{v - 1}:v]select='{select(x)}',settb=1/90000,setpts=N*3000,crop={width}:{h}:{u}:{w},scale=720:{outH}:flags=lanczos,setsar=1,format=yuv420p[c{v}]"
        )
    filters.append("[c1][c2]hstack=inputs=2:shortest=1,split=2[full][tmp]")
    filters.append("[tmp]scale=1080:-2:flags=lanczos[site]")
    args = [
        "ffmpeg",
        "-nostdin",
        "-y",
        "-v",
        "error",
        "-filter_complex_threads",
        "2",
        *inputs,
        "-filter_complex",
        ";".join(filters),
    ]
    for k, out, crf in [("full", full, 19), ("site", web, 25)]:
        args += [
            "-map",
            f"[{k}]",
            "-an",
            "-map_metadata",
            "-1",
            "-r",
            "30",
            "-threads",
            "3",
            "-c:v",
            "libx264",
            "-g",
            "48",
            "-preset",
            "fast",
            "-pix_fmt",
            "yuv420p",
            "-crf",
            str(crf),
            "-movflags",
            "+faststart",
            out,
        ]
    sp.run(args, check=True)
    check(full, len(aa))
    check(web, len(aa))
    print(
        i, len(aa), round(full.stat().st_size / 1e6, 1), round(web.stat().st_size / 1e6, 1), flush=True
    )


if __name__ == "__main__":
    (OUT / "资源").mkdir(exist_ok=True)
    (W / "网页视频").mkdir(exist_ok=True)
    order = list(map(int, sys.argv[1:])) or [3, 11, 12, 14, 1, 2, 4, 5, 6, 7, 8, 9, 10, 13, 15]
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(emit, order))
