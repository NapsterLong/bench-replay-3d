"""Compile self-contained lift replays and a separate static site extension."""

from base import *
from exporter import title
import gzip, base64, shutil, subprocess as sp

WEB = C / "web"
HOST = W / "站点"


def change(s, a, b):
    if a not in s:
        raise ValueError("Template changed: " + a[:70])
    return s.replace(a, b)


def build_nav(active, online):
    names = [
        ("b", "卧推", "68", "./"),
        ("s", "深蹲", "36", "squat.html"),
        ("d", "罗马尼亚硬拉", "81", "deadlift.html"),
    ]
    if not online:
        names = names[1:]
    links = []
    for code, display, n, link in names:
        if not online:
            link = display + "_肌群分析.html"
        current = ' aria-current="page"' if code == active else ""
        links.append(f'<a href="{link}"{current}>{display}<span>{n} 次</span></a>')
    note = "25 组训练　185 次动作" if online else "15 组训练　117 次动作"
    return (
        '<div class="liftsbar"><nav aria-label="切换训练项目" class="inside"><b>力量训练</b><div>'
        + "".join(links)
        + f"</div><small>{note}</small></nav></div>"
    )


def helptext(key):
    s = (WEB / "lift_help.html").read_text()
    if key == "d":
        purpose = "罗马尼亚硬拉从站姿开始，膝微屈，屈髋后移，再伸髋回到站立。主要观察臀大肌和腘绳肌群对应的动作，躯干稳定与膝部控制同样重要。杠铃无需碰地。"
        codes = "髋后移关联臀部和腿后侧，后段额外屈膝关联大腿前后侧，杠腿间距或横移关联髋和躯干，杠身倾斜关联躯干，行程变化关联后侧链。"
    else:
        purpose = "杠铃深蹲主要观察屈髋、屈膝和起身时髋膝共同伸展。臀大肌、股四头肌为重点，腿后侧和躯干也有协同作用。站距和躯干前倾可以因人而异。"
        codes = "膝部轨迹关联对应侧大腿前侧，起身前倾关联髋和躯干，杠路与行程关联臀部和股四头肌，髋横移关联臀部，杠身水平关联躯干。"
    return s.replace("@@PURPOSE@@", purpose).replace("@@SIGNALS@@", codes)


def template(cat, online):
    key = cat["code"]
    name = cat["name"]
    s = (WEB / "muscle.html").read_text().split('<template id="methods">')[0]
    s = change(
        s, "<body>", f'<body class="{"squat" if key == "s" else "rdl"}">' + build_nav(key, online)
    )
    s = change(
        s,
        "<title>卧推复盘 · 肌群与动作</title>",
        f"""<meta name="robots" content="noindex,nofollow,noarchive">
<meta name="theme-color" content="#0c382f"><title>{name}复盘 · 双机位肌群分析</title>""",
    )
    s = s.replace(
        "当前设备以彩色骨架显示",
        '当前设备以彩色骨架显示。<a data-movie href="#" rel="noopener" target="_blank">打开本组视频</a>',
    )
    if online:
        s = s.replace("<title>", '<link rel="icon" href="assets/bench.svg"><title>')
    s = change(s, "<h1>卧推复盘</h1>", f"<h1>{name}复盘</h1>")
    s = s.replace('<div class="scoreline">', '<div class="scoreline" id="scoreline">')
    s = s.replace("上身近景", "跟随近景").replace("完整全身", "全身斜前").replace("脚端", "正面")
    s = s.replace("卧推架", "训练台").replace("近景淡化器械", "淡化器械")
    s = s.replace(
        '<label><input type="checkbox" id="plates"',
        '<label id="plateControl"><input type="checkbox" id="plates"',
    )
    s = s.replace("下载模型与评分", "报告与下载")
    s = s.replace(
        '<i data-icon="Download"></i></button>',
        '<i data-icon="Download"></i><span>报告与下载</span></button>',
    )
    s = s.replace(
        '<p id="vidError" hidden>未能解码原片。仍可回放模型。</p>',
        """<div hidden id="filmLoading" role="status">正在载入两路画面…</div>
 <div id="vidError" hidden>双机位暂不可用。<button class="soft" id="retryFilm">重试</button></div>""",
    )
    s = s.replace('<p id="match">', '<div id="phaseEvidence"></div><p id="match">')
    s = (
        s.replace("本次外力矩变化", "本次动作曲线")
        .replace("单位 N·m/kg", "角度与力矩")
        .replace("按外力矩曲线定位", "按动作曲线定位")
    )
    s = s.replace(
        "三行纵轴独立缩放。空白处缺少可用读数，曲线只反映所选假设下的力矩分量。",
        "四行使用独立刻度。比较同一行的变化，不要将角度或关节力矩当作肌肉激活率。",
    )
    s = (
        s.replace("外力矩分量 · N·m/kg", "角度或力矩 · N·m/kg")
        .replace("双手横向受力假设", "左右分担假设")
        .replace("仅竖直", "各 50%")
        .replace("向内 15%", "左 45%")
        .replace("向外 15%", "左 55%")
    )
    s = s.replace(
        "颜色表示动作与目标肌群功能的对应情况，亮度参考关节外力矩。视频无法测出肌电、单块肌肉出力或诊断体态。",
        "颜色对应动作复核，亮度参考角度或简化力矩。视频无法测出单块肌肉发力，也不能诊断体态。",
    )
    s = s.replace("下载全部评分", "下载 117 次评分")
    s = s.replace('明细<i data-icon="ChevronRight"></i>', "明细")
    method = "lower/method.html" if online else "建模与精度说明.html"
    report = "lower/" + key + "-report.pdf" if online else name + "_逐次复盘.pdf"
    s = s.replace(
        '<section class="record">',
        f'''<div class="library">
  <a data-movie href="#" target="_blank" rel="noopener"><i data-icon="Play"></i>本组分析视频</a>
  <a id="pdfLink" href="{report}" target="_blank" rel="noopener"><i data-icon="BookOpen"></i>{name}逐次报告</a>
  <a href="{method}" id="accuracy" target="_blank" rel="noopener"><i data-icon="ClipboardList"></i>建模与精度说明</a>
  <a href="{"lower/review.html" if online else "打开训练复盘.html"}" target="_blank" rel="noopener"><i data-icon="ListVideo"></i>15 组总览与速览</a>
  <small>双机位同步　·　{len(cat["sets"])} 组　{cat["total"]} 次</small>
 </div><section class="record">''',
    )
    return s + helptext(key) + "\n<!--DATA-->\n<script>/*APP*/</script></body></html>"


def bundle():
    f = D / "lifts.js"
    sp.run(
        [
            WEB / "node_modules/.bin/esbuild",
            WEB / "lift_app.mjs",
            "--bundle",
            "--target=safari16,chrome110",
            "--minify",
            "--format=iife",
            "--outfile=" + str(f),
        ],
        check=True,
    )
    return f.read_text().replace("</script", "<\\/script")


def jsonembed(id_, s):
    return (
        '<script type="application/octet-stream" id="local-'
        + id_
        + '">'
        + s.replace("</script", "<\\/script")
        + "</script>\n"
    )


def mediaembed(id_, src):
    return jsonembed(id_, base64.b64encode(src.read_bytes()).decode("ascii"))


def wire(src, dest):
    data = src.read_bytes()
    packed = gzip.compress(data, compresslevel=8, mtime=0)
    assert gzip.decompress(packed) == data
    dest.with_name(dest.name + ".bin").write_bytes(packed)
    if dest.is_file() and dest.read_bytes() == data:
        dest.unlink()


def make(online=True, local=True):
    js = bundle()
    navigation = (WEB / "strength_nav.css").read_text().rstrip() + "\n\n"
    css = "\n".join(
        [
            (WEB / "muscle.css").read_text(),
            (WEB / "hosted.css").read_text(),
            navigation,
            (WEB / "lift.css").read_text(),
        ]
    )
    licenses = (
        "\n\n".join((WEB / "node_modules" / x / "LICENSE").read_text() for x in ["three", "lucide"])
        + "\n\n"
        + (WEB / "fflate.LICENSE").read_text()
    )
    lower = HOST / "lower"
    if online:
        for key in ("models", "motion", "films", "tables"):
            (lower / key).mkdir(exist_ok=True, parents=True)
        (lower / "lifts.js").write_text(js)
        (lower / "lifts.css").write_text(css)
        (lower / "licenses.txt").write_text(licenses)
        (lower / "nav.css").write_text(navigation)
        shutil.copyfile(OUT / "117次动作评分与建议.csv", lower / "scores.csv")
        shutil.copyfile(OUT / "702项评分明细.csv", lower / "itemized.csv")
    for key in "ds":
        data = (D / ("catalog-" + key + ".json")).read_text()
        cat = json.loads(data)
        name = cat["name"]
        for m in cat["sets"].values():
            m.pop("bodyHeight", None)
        catalog = jsonembed("catalog", json.dumps(cat, ensure_ascii=False, separators=(",", ":")))
        if online:
            s = template(cat, True).replace(
                "<style>/*STYLE*/</style>", '<link rel="stylesheet" href="lower/lifts.css">'
            )
            s = s.replace("<!--DATA-->", catalog).replace(
                "<script>/*APP*/</script>", '<script src="lower/lifts.js"></script>'
            )
            (HOST / ("squat.html" if key == "s" else "deadlift.html")).write_text(s)
            for k, m in cat["sets"].items():
                id_ = m["uid"]
                wire(OUT / "模型" / (m["name"] + ".glb"), lower / "models" / (id_ + ".glb"))
                wire(D / ("motion-" + id_ + ".json"), lower / "motion" / (id_ + ".json"))
                if not (lower / "films" / (id_ + ".mp4")).exists():
                    shutil.copyfile(W / "网页视频" / (id_ + ".mp4"), lower / "films" / (id_ + ".mp4"))
                wire(OUT / "逐帧数据" / (m["name"] + "_逐帧.csv"), lower / "tables" / (id_ + ".csv"))
            for src, dst in [(OUT / (name + "_逐次复盘.pdf"), lower / (key + "-report.pdf"))]:
                if src.is_file():
                    shutil.copyfile(src, dst)
        if local:
            s = template(cat, False).replace("/*STYLE*/", css).replace("/*APP*/", js)
            top, bottom = s.split("<!--DATA-->")
            work = D / (key + "-building.html")
            with work.open("w") as fp:
                fp.write(top + catalog)
                fp.write(mediaembed("details", OUT / "117次动作评分与建议.csv"))
                fp.write(mediaembed("items", OUT / "702项评分明细.csv"))
                for k, m in cat["sets"].items():
                    id_ = m["uid"]
                    fp.write(mediaembed(k + "-model", OUT / "模型" / (m["name"] + ".glb")))
                    fp.write(mediaembed(k + "-movie", W / "网页视频" / (id_ + ".mp4")))
                    fp.write(mediaembed(k + "-table", OUT / "逐帧数据" / (m["name"] + "_逐帧.csv")))
                    fp.write(jsonembed(k + "-motion", (D / ("motion-" + id_ + ".json")).read_text()))
                fp.write("<!--" + licenses.replace("--", "—") + "-->" + bottom)
            work.replace(OUT / (name + "_肌群分析.html"))
        print(key, "built", flush=True)


if __name__ == "__main__":
    make(True, "--web-only" not in sys.argv)
