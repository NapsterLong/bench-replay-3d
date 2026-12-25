"""Optional fallback video for a phone without WebGL. One public asset at a time."""

from base import *
from clips import check as verify
from concurrent.futures import ThreadPoolExecutor
from subprocess import run


def generate(row):
    uid, src, frames = row
    out = W / "站点/lower/movies" / (uid + ".mp4")
    if out.exists():
        verify(out, frames)
        return
    tmp = D / (uid + "-compressed.mp4")
    run(
        [
            "ffmpeg",
            "-y",
            "-nostdin",
            "-v",
            "error",
            "-threads",
            "2",
            "-i",
            src,
            "-filter_threads",
            "1",
            "-vf",
            "scale=1280:720:flags=lanczos",
            "-map_metadata",
            "-1",
            "-an",
            "-c:v",
            "libx264",
            "-threads",
            "3",
            "-preset",
            "medium",
            "-crf",
            "26",
            "-pix_fmt",
            "yuv420p",
            "-g",
            "60",
            "-movflags",
            "+faststart",
            tmp,
        ],
        check=True,
    )
    assert tmp.stat().st_size < 24 * 1024**2
    verify(tmp, frames)
    tmp.replace(out)
    print(uid, frames, out.stat().st_size, flush=True)


def prepare():
    (W / "站点/lower/movies").mkdir(exist_ok=True, parents=True)
    items = [
        (k, OUT / "视频" / (m["name"] + "_肌群复盘.mp4"), m["n"])
        for k, m in load(D / "lift-index.json").items()
    ]
    items.insert(0, ("overview", OUT / "十五组肌群速览.mp4", 2062))
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(generate, items))


if __name__ == "__main__":
    prepare()
