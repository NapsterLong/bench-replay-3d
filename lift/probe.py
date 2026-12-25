from pathlib import Path
import os, sys, json, subprocess as sp, concurrent.futures as cf

X = Path(os.environ["X"])
W = Path(os.environ["W"])


def probe(key):
    i, v = key
    src = X / ("视角" + str(v)) / (str(i) + ".mp4")
    out = W / "cache" / f"{i:02d}-{v}"
    info = json.loads(
        sp.check_output(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", src])
    )
    s = next(s for s in info["streams"] if s["codec_type"] == "video")
    dur = float(s["duration"])
    ang = next((side["rotation"] for side in s.get("side_data_list", []) if "rotation" in side), 0)
    print(
        i,
        v,
        s["width"],
        s["height"],
        ang,
        s["codec_name"],
        s["r_frame_rate"],
        round(dur, 2),
        s["nb_frames"],
        s.get("tags", {}).get("creation_time"),
        flush=True,
    )
    out.with_suffix(".json").write_text(json.dumps(info, ensure_ascii=False))
    sp.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-threads",
            "2",
            "-ss",
            str(dur * 0.53),
            "-i",
            src,
            "-an",
            "-frames:v",
            "1",
            "-vf",
            "scale=450:-2",
            "-q:v",
            "2",
            str(out) + ".jpg",
        ],
        check=True,
    )
    sp.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-threads",
            "1",
            "-i",
            src,
            "-vn",
            "-ac",
            "1",
            "-ar",
            "24000",
            "-f",
            "f32le",
            str(out) + ".pcm",
        ],
        check=True,
    )


if __name__ == "__main__":
    with cf.ThreadPoolExecutor(3) as pool:
        list(pool.map(probe, [(i, v) for i in range(1, 16) for v in (1, 2)]))
