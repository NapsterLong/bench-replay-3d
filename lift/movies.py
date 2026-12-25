"""Render the actual web GLBs frame by frame. Match the corresponding silent paired clips."""

import sys, os, base64, json
from pathlib import Path
from tempfile import TemporaryDirectory
from subprocess import run, Popen, PIPE
from time import monotonic
from playwright.sync_api import sync_playwright
from muscle_video import verify

C = Path(os.environ["C"])
W = Path(os.environ["W"])
D = W / "cache"
O = W / "交付"
OUT = O / "视频"
allmeta = json.loads((O / "分析索引.json").read_text())
catalog = {m["uid"]: m for obj in allmeta.values() for m in obj["sets"].values()}


def setup(browser, tmp):
    page = browser.new_page(viewport={"width": 1100, "height": 800})
    page.set_default_timeout(55000)
    js = tmp / "render.js"
    run(
        [
            C / "web/node_modules/.bin/esbuild",
            C / "web/lift_video.mjs",
            "--bundle",
            "--format=iife",
            "--minify",
            "--target=chrome110",
            "--outfile=" + str(js),
        ],
        check=True,
    )
    page.add_script_tag(path=js)
    return page


def make(page, k, tmp, test=False):
    m = catalog[k]
    target = OUT / (m["name"] + "_肌群复盘.mp4")
    if target.is_file() and not test:
        verify(target, m["n"])
        print(k, "present", flush=True)
        return
    data = json.loads((D / f"motion-{k}.json").read_text())
    index = dict(name=m["athlete"], muscles=allmeta[k[0]]["muscles"], rules=allmeta[k[0]]["rules"])
    payload = dict(
        info=m,
        index=index,
        dat=data,
        model64=base64.b64encode((O / "模型" / (m["name"] + ".glb")).read_bytes()).decode(),
    )
    page.evaluate("x=>renderSet(x)", payload)
    a, b = 0, m["n"]
    if test:
        a = m["reps"][0]["b"] - 15
        b = a + 38
    sq = m["i"] >= 11
    filters = f"[1:v]trim=start_frame={a}:end_frame={b},setpts=PTS-STARTPTS,scale={480 if sq else 576}:384:flags=lanczos[cam];[0:v]format=yuv420p[base];[base][cam]overlay={1052 if sq else 1004}:154:shortest=1,format=yuv420p"
    dest = tmp / (k + ".mp4")
    opts = [
        "ffmpeg",
        "-y",
        "-nostdin",
        "-v",
        "error",
        "-filter_complex_threads",
        "2",
        "-f",
        "image2pipe",
        "-vcodec",
        "mjpeg",
        "-threads",
        "2",
        "-framerate",
        "30",
        "-i",
        "pipe:0",
        "-threads",
        "2",
        "-i",
        O / "资源" / (k + ".mp4"),
        "-filter_complex",
        filters,
        "-map_metadata",
        "-1",
        "-an",
        "-c:v",
        "libx264",
        "-threads",
        "4",
        "-preset",
        "fast",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        dest,
    ]
    t = monotonic()
    with Popen(opts, stdin=PIPE) as enc:
        try:
            for f in range(a, b, 8):
                for jpg in page.evaluate("x=>renderBatch(x)", [f, min(b, f + 8)]):
                    enc.stdin.write(base64.b64decode(jpg))
                if f > 0 and f % 600 == 0:
                    print(k, f, "/", b, round(monotonic() - t, 1), flush=True)
        finally:
            enc.stdin.close()
    if enc.returncode:
        raise ValueError(k + " encoder failed")
    verify(dest, b - a)
    print(k, b - a, round(monotonic() - t, 1), "seconds", flush=True)
    if test:
        run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-ss",
                "0.5",
                "-i",
                dest,
                "-frames:v",
                "1",
                W / "tests" / ("film-" + k + ".jpg"),
            ],
            check=True,
        )
    else:
        os.replace(dest, target)


def preview(keys, name):
    segments = []
    inputs = []
    parts = []
    total = 0
    for j, key in enumerate(keys):
        m = catalog[key]
        # A full cycle free from footage limitations where possible.
        pool = [r for r in m["reps"] if not r["warn"]] or m["reps"]
        if j % 2:
            chosen = max(pool, key=lambda r: r["score"])
        else:
            chosen = min(pool, key=lambda r: r["score"])
        a, b = chosen["lo"], chosen["hi"]
        inputs += ["-threads", "1", "-i", OUT / (m["name"] + "_肌群复盘.mp4")]
        segments.append(f"[{j}:v]trim=start_frame={a}:end_frame={b + 1},setpts=PTS-STARTPTS[v{j}]")
        parts.append(f"[v{j}]")
        total += b - a + 1
    segments.append("".join(parts) + f"concat=n={len(keys)}:v=1:a=0[out]")
    dest = O / name
    run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-filter_complex_threads",
            "2",
            *inputs,
            "-filter_complex",
            ";".join(segments),
            "-map",
            "[out]",
            "-an",
            "-c:v",
            "libx264",
            "-threads",
            "4",
            "-preset",
            "fast",
            "-crf",
            "18",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            dest,
        ],
        check=True,
    )
    verify(dest, total)
    print(name, total, round(total / 30, 2), flush=True)


def main():
    OUT.mkdir(exist_ok=True)
    test = "--test" in sys.argv
    keys = [k for k in sys.argv if k in catalog] or list(catalog)
    if "--preview" not in sys.argv:
        with TemporaryDirectory(dir=W) as td, sync_playwright() as p:
            b = p.chromium.launch(
                channel="chrome",
                headless=True,
                args=["--enable-unsafe-swiftshader", "--disable-background-networking"],
            )
            page = setup(b, Path(td))
            for k in keys:
                make(page, k, Path(td), test)
            b.close()
    if not test and len(keys) == 15:
        preview(sorted(keys, key=lambda k: catalog[k]["i"]), "十五组肌群速览.mp4")


if __name__ == "__main__":
    main()
