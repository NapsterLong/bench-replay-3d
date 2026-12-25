"""Recheck ambiguous proxy-image matches against the original full-resolution decode."""

from clips import *
import re


def framewindow(src, g, f, width, height, count):
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-threads",
        "3",
        "-i",
        src,
        "-an",
        "-filter_threads",
        "2",
        "-vf",
        f"select='between(n,{f},{f + count - 1})',{g},format=gray",
        "-frames:v",
        str(count),
        "-fps_mode",
        "passthrough",
        "-f",
        "rawvideo",
        "pipe:1",
    ]
    return np.frombuffer(sp.check_output(cmd), np.uint8).reshape(count, height, width)


def compare(i, j):
    tag = code(i)
    q = np.load(D / f"pairs{i:02d}.npz")
    u, v, w, h = [int(1.5 * a) for a in crop(i, 2)]
    sq = i > 10
    height = 1152 if sq else 960
    idx = int(q["b"][j])
    src = Path(os.environ["X"]) / "视角2" / f"{i}.mp4"
    ref = framewindow(
        src, f"crop={w}:{h}:{u}:{v},scale=720:{height}:flags=lanczos", idx - 3, 720, height, 7
    )
    full = framewindow(OUT / "资源" / (tag + ".mp4"), f"crop=720:{height}:720:0", j, 720, height, 1)[0]
    web = framewindow(
        W / "网页视频" / (tag + ".mp4"),
        f"crop=540:{int(height * 0.75)}:540:0,scale=720:{height}:flags=lanczos",
        j,
        720,
        height,
        1,
    )[0]
    scores = []
    for target in [full, web]:
        # Contrast-insensitive multichannel edge error.
        blur = lambda img: cv2.GaussianBlur(img, (7, 7), 1.45)
        tp = blur(target)
        val = [float(np.mean(cv2.absdiff(blur(f), tp).astype("float32") ** 2)) for f in ref]
        scores.append(val)
    print(i, j, idx, np.argmin(scores, 1) - 3, np.round(scores, 1).tolist(), flush=True)
    return dict(i=i, f=j, source=idx, errors=scores)


if __name__ == "__main__":
    items = [
        (int(x), int(y))
        for x, y in re.findall(r"^retest (\d+) 2 (\d+)", (W / "retest.log").read_text(), re.M)
    ]
    dump(R / "media_secondary.json", [compare(i, j) for i, j in items])
