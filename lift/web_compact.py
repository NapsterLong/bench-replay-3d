"""Bandwidth-limited public video adapters. Originals and full local clips stay intact."""

import os, sys, json, subprocess as sp
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from tempfile import TemporaryDirectory

W = Path(os.environ["W"])
O = W / "交付"
D = W / "cache"
WEB = W / "站点" / "lower"


def compact(params):
    category, key, src, n, target_kbps, width = params
    dest = (W / "站点卧推视频" if category == "bench" else WEB / category) / (key + ".mp4")
    dest.parent.mkdir(exist_ok=True, parents=True)
    if dest.exists() and dest.stat().st_size < 1.20 * target_kbps * 1000 * n / 30 / 8:
        return
    ratio = (
        "16:9" if category == "movies" or key == "highlights" else ("5:4" if key[0] == "s" else "3:2")
    )
    filt = f"scale={width}:-2:flags=lanczos,setsar=1"
    with TemporaryDirectory(dir=D) as td:
        t = Path(td)
        file = t / "new.mp4"
        for part in [1, 2]:
            args = [
                "ffmpeg",
                "-nostdin",
                "-hide_banner",
                "-v",
                "error",
                "-y",
                "-threads",
                "2",
                "-i",
                src,
                "-an",
                "-filter_threads",
                "1",
                "-vf",
                filt,
                "-map_metadata",
                "-1",
                "-c:v",
                "libx264",
                "-preset",
                "medium",
                "-b:v",
                str(target_kbps) + "k",
                "-g",
                "60",
                "-threads",
                "3",
                "-pix_fmt",
                "yuv420p",
                "-pass",
                str(part),
                "-passlogfile",
                t / "encode",
                "-fps_mode",
                "passthrough",
            ]
            args += ["-movflags", "+faststart", file] if part == 2 else ["-f", "null", "-"]
            sp.run(args, check=True)
        metadata = json.loads(
            sp.check_output(
                [
                    "ffprobe",
                    "-v",
                    "error",
                    "-count_frames",
                    "-show_streams",
                    "-show_format",
                    "-of",
                    "json",
                    file,
                ]
            )
        )
        video = metadata["streams"][0]
        assert video["r_frame_rate"] == "30/1" and int(video["nb_read_frames"]) == n
        assert video["width"] == width and video["display_aspect_ratio"] == ratio
        assert "location" not in str(metadata["format"]).lower() and len(metadata["streams"]) == 1
        print(category, key, n, round(file.stat().st_size / 1048576, 3), flush=True)
        os.replace(file, dest)


def main():
    catalog = json.loads((D / "lift-index.json").read_text())
    work = []
    for k, m in catalog.items():
        work.append(("films", k, O / "资源" / (k + ".mp4"), m["n"], 514, 900))
    work.append(("movies", "overview", O / "十五组肌群速览.mp4", 2062, 540, 1024))
    for k, m in catalog.items():
        work.append(("movies", k, O / "视频" / (m["name"] + "_肌群复盘.mp4"), m["n"], 434, 1024))
    with ThreadPoolExecutor(2) as ex:
        list(ex.map(compact, work))
    print(
        "site media size",
        round(sum(f.stat().st_size for f in WEB.rglob("*.mp4")) / 2**20, 1),
        flush=True,
    )


if __name__ == "__main__":
    main()


def compact_bench():
    data = Path(os.environ.get("BENCH_DATA", Path(os.environ["C"]).parent / "数据"))
    original = data / "成果"
    bench = json.loads((original / "cache/index.json").read_text())

    work = [
        ("bench", k, original / "交付/资源" / (k + ".mp4"), m["n"], 515, 900) for k, m in bench.items()
    ]
    work.append(("bench", "highlights", data / "运行/肌群分析/十组肌群速览.mp4", 1467, 584, 1024))
    with ThreadPoolExecutor(2) as ex:
        list(ex.map(compact, work))
