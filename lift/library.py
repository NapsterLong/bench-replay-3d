"""Build an offline jump list from the review catalog. No external assets required."""

from base import C, OUT, W, load
from html import escape
import base64
import subprocess
import shutil
import zipfile


def make():
    data = load(OUT / "分析索引.json")
    page = (C / "web/lift_home.html").read_text()
    poster = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-ss",
            "2.5",
            "-i",
            OUT / "十五组肌群速览.mp4",
            "-frames:v",
            "1",
            "-vf",
            "scale=1080:-2",
            "-q:v",
            "2",
            "-c:v",
            "mjpeg",
            "-f",
            "image2pipe",
            "-",
        ]
    )
    alerts = []
    rows = []
    for k in ["d", "s"]:
        cat = data[k]
        movement = escape(cat["name"])
        for person, who in cat["people"].items():
            finding = who["alerts"][0] if who["alerts"] else None
            if not finding:
                continue
            lab = escape(finding["label"])
            desc = escape(who["name"]) + " · " + movement
            alerts.append(f"""<button class="focus" data-p="{person}" data-k="{k}" data-f="{finding["key"]}" aria-label="只看{desc}的{lab}提示，共 {finding["n"]} 次">
            <span>{desc}<b>{lab}</b></span><span><em>{finding["n"]}</em> / {who["n"]} 次</span><i aria-hidden="true">→</i></button>""")
        for ident, m in cat["sets"].items():
            person = m["person"]
            name = escape(m["athlete"])
            code = f"{m['i']:02}"
            label = f"{name} · 第 {m['set']} 组"
            base = f"{movement}_肌群分析.html#{ident}-"
            reps = []
            for r in m["reps"]:
                ids = " ".join(q["key"] for q in r["events"])
                reasons = (
                    "、".join(q["label"] for q in r["quality"] if q["alert"]) or "没有稳定触发复核项"
                )
                desc = (
                    f"{movement} · {label} · 第 {r['num']} 次，{r['score']} 分，{reasons}。{r['status']}"
                )
                marker = "alert" if ids else "ok"
                reps.append(f"""<a class="rep {marker}" data-f="{ids}" title="{escape(desc)}" aria-label="{escape(desc)}"
                    href="{base}{r["num"]}"><small>{r["num"]:02} 次</small>{r["score"]}</a>""")
            stem = escape(m["name"])
            rows.append(f"""<article data-p="{person}" data-k="{k}" class="row">
            <div class="subject"><span>{code}</span><a href="{base}1"><b>{label}</b>{movement}</a></div>
            <div class="times">{"".join(reps)}</div>
            <div class="exports"><a href="视频/{stem}_肌群复盘.mp4">看视频</a><a href="模型/{stem}.glb" download>GLB</a><a href="逐帧数据/{stem}_逐帧.csv" download>逐帧表</a></div>
            </article>""")
    options = "".join(
        f'<button data-pick="{id_}" aria-pressed="false">{escape(p["name"])}</button>'
        for id_, p in data["s"]["people"].items()
    )
    page = (
        page.replace("@@POSTER@@", base64.b64encode(poster).decode())
        .replace("@@ALERTS@@", "".join(alerts))
        .replace("@@ROWS@@", "".join(rows))
        .replace("@@PEOPLE@@", options)
    )
    assert "@@" not in page
    path = OUT / "打开训练复盘.html"
    path.write_text(page)
    print(path.name, len(rows), "组")
    archive = OUT / "深蹲硬拉_15个动态模型.zip"
    files = [OUT / "模型" / (m["name"] + ".glb") for cat in data.values() for m in cat["sets"].values()]
    assert len(set(files)) == 15
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=5) as bundle:
        for model in files:
            bundle.write(model, model.name)
    with zipfile.ZipFile(archive) as bundle:
        assert bundle.testzip() is None
        for model in files:
            assert bundle.read(model.name) == model.read_bytes()
    online = page.replace('href="深蹲硬拉_15个动态模型.zip" download', 'href="#"')
    lower = W / "站点/lower"
    lower.mkdir(parents=True, exist_ok=True)
    for key, cat in data.items():
        ref = cat["name"] + "_肌群分析.html"
        target = "../" + ("squat" if key == "s" else "deadlift") + ".html"
        online = online.replace(ref, target).replace(cat["name"] + "_逐次复盘.pdf", key + "-report.pdf")
        for ident, m in cat["sets"].items():
            uid = m["uid"]
            stem = escape(m["name"])
            online = online.replace(f"视频/{stem}_肌群复盘.mp4", f"movies/{uid}.mp4")
            for folder, save, section, ext in [
                ("模型", stem + ".glb", "models", "glb"),
                ("逐帧数据", stem + "_逐帧.csv", "tables", "csv"),
            ]:
                src = f'href="{folder}/{save}" download'
                assert src in online
                new = (
                    f'href="{target}#{ident}-1" data-pack="{section}/{uid}.{ext}.bin" data-save="{save}"'
                )
                online = online.replace(src, new)
    for f, new in [
        ("机位同步与组别", "times"),
        ("低位与起身抽查", "checks"),
        ("独立抽查", "hold"),
        ("方案比较抽帧", "comparison"),
    ]:
        shutil.copyfile(OUT / "方法" / (f + ".csv"), lower / (new + ".csv"))
        online = online.replace("方法/" + f + ".csv", new + ".csv")
    for f, new in [
        ("建模与精度说明.html", "method.html"),
        ("117次动作评分与建议.csv", "scores.csv"),
        ("702项评分明细.csv", "itemized.csv"),
        ("十五组肌群速览.mp4", "movies/overview.mp4"),
    ]:
        online = online.replace(f, new)
    online = online.replace(
        '<strong class="brand">',
        '<a href="../" class="brand" aria-label="返回力量训练首页"><strong style="display:contents">',
    ).replace("训练复盘</strong>", "训练复盘</strong></a>")
    online = online.replace(
        '<div id="result">', '<p hidden role="status" id="downloadStatus"></p><div id="result">'
    )
    online = online.replace("</body>", '<script src="downloads.js"></script></body>')
    online = online.replace(
        "<head>",
        '<head><meta name="robots" content="noindex,nofollow,noarchive"><link rel="icon" href="../assets/bench.svg">',
    )
    web = C / "web"
    subprocess.run(
        [
            web / "node_modules/.bin/esbuild",
            web / "lift_download.mjs",
            "--bundle",
            "--target=safari16,chrome110",
            "--minify",
            "--format=iife",
            "--outfile=" + str(lower / "downloads.js"),
        ],
        check=True,
    )
    (lower / "review.html").write_text(online)


if __name__ == "__main__":
    make()
