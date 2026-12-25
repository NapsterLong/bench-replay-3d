"""Paired evidence and individualized coaching. Compile printable HTML and local PDF."""

from html import escape
from pathlib import Path
from base64 import b64encode
import os, json, sys
from statistics import median
from playwright.sync_api import sync_playwright
import muscle_report as benchprint
from muscle_report import header
from reportframes import selected

W = Path(os.environ["W"])
O = W / "交付"
T = W / "printframes"
WEB = Path(os.environ["C"]) / "web"
C = json.loads((O / "分析索引.json").read_text())


def photo(stem):
    return (
        '<img alt="复核时刻" src="data:image/jpeg;base64,'
        + b64encode((T / (stem + ".jpg")).read_bytes()).decode()
        + '">'
    )


def front(cat):
    n = cat["name"]
    people = cat["people"]
    sets = cat["sets"]
    sq = cat["code"] == "s"
    quick = "".join(
        f"""<a href="#{k}"><b>{escape(p["name"])}</b>
  <span>{p["n"]} 次　{len(p["comparison"])} 组训练</span><strong>{p["mean"]:.1f} <small>分</small></strong></a>"""
        for k, p in people.items()
    )
    count = sum(bool(r["events"]) for m in sets.values() for r in m["reps"])
    sm = sets["z1"] if sq else sets["z2"]
    rep = next(
        r for r in sm["reps"] if not r["warn"] and (not r["events"] if sq else r["focus"] == "late")
    )
    ref = sm["uid"] + "_" + str(rep["num"])
    aim = (
        "观察髋、膝如何配合下蹲与起身，再看杠心、躯干前倾和左右变化。停顿本身不扣分，也不按单一深度或膝盖是否超过脚尖评价。"
        if sq
        else "从站姿开始，看髋部怎样向后移动、膝部在下放后段怎样变化，再看杠铃和腿的相对位置。杠铃无需碰地。"
    )
    return (
        header("双机位三维复盘", "个人训练记录　/　阅读指南")
        + f"""
 <div class="intro"><small>{len(sets)} 组训练　 {cat["total"]} 次动作　 {sum(m["n"] for m in sets.values()):,} 帧</small>
 <h1>{n} · 肌群与动作</h1><p>{aim}</p></div>
 <div class="hero">{photo(ref + "a")}</div>
 <div class="caption"><b>{escape(sm["athlete"])}　第 {sm["set"]} 组 · 第 {rep["num"]} 次</b><span>示例　{rep["headline"]}</span></div>
 <div class="key"><span>● 绿　动作符合预期</span><span>● 红　回看对应动作</span><span>● 灰　参数或画面受限</span></div>
 <div class="pick">{quick}</div>
 <h3>怎样用这份报告</h3>
 <p>点击姓名进入个人总览，点击分数跳到逐次详情。左右图取模型和两路实拍的同一时刻。优先显示复核帧，没有稳定提示时显示最低点。页内的“最低点原片时间”可用于双机位原文件定位。</p>
 <p>本批有 {count} 次触发至少一项复核规则。红色标在相关区域，不能判定某块肌肉出力错误。组内技术分不用于比较两人的力量。肌群表面为运动示意，未测量肌电、真实杠重或足底压力。</p>
 <a class="method" href="#rules">查看评分方法、适用范围与资料</a>"""
    )


def overview(cat, k):
    person = cat["people"][k]
    name = escape(person["name"])
    rows = ""
    for code, m in cat["sets"].items():
        if code[0] != k:
            continue
        tiles = "".join(
            f"""<a class="score {"signal" if r["events"] else ""}" href="#{code}-{r["num"]}"><small>{r["num"]} 次</small><b>{r["score"]}</b></a>"""
            for r in m["reps"]
        )
        rows += (
            f'<div class="scores"><b>第 {code[1]} 组</b>{tiles}<b class="end">{m["avg"]:.1f}</b></div>'
        )
    text = ""
    top = person["alerts"][: 2 if len(person["comparison"]) == 5 else 3]
    for item in top:
        text += f"""<div class="finding"><h3>{item["label"]}　{item["n"]} / {item["total"]} 次，涉及 {item["groups"]} 组</h3>
  <p>{item["direction"]}{item["explain"]}</p><p>{item["plan"]}</p></div>"""
    special = (
        "<p>视频 14 有人随行保护，远侧杠片局部被挡。计数只表示可辨认的动作周期，不能据此判定独立完成。</p>"
        if cat["code"] == "s" and k == "c"
        else ""
    )
    return (
        header("个人总览　/　" + name, cat["name"])
        + f"""
 <div class="intro compact"><small>{len(person["comparison"])} 组　/　{person["n"]} 次</small>
 <h1>{name}　<span>{person["mean"]:.1f} 分</span></h1></div>
 <div class="sheading"><b>各次技术分</b><span>浅红底表示有复核提示，点击分数查看详情</span><b class="end">组均</b></div>{rows}
 <h2>下次先观察什么　<a class="goPlan" href="#{k}plan">查看三周复测计划</a></h2>{text}
 <div class="finding"><h3>组末速度变化</h3>
 <p>{person["comparable"]} 组中有 {person["slower"]} 组的末次起身用时比前半组中位数增加至少 25%。仅作为节奏对照，不能据此判断疲劳程度。</p>{special}</div>
 <div class="practice"><b>复核顺序</b><p>先确认目标、杠位与负荷是否相近，回看原片，再用较轻负荷复拍。若多次训练仍有同侧偏差，可请教练现场检查，暂不推断具体体态或肌力问题。</p></div>"""
    )


def plan(cat, code):
    p = cat["people"][code]
    sq = cat["code"] == "s"
    notes = "".join("<p>" + escape(x) + "</p>" for x in p["observations"])
    steps = "".join(f'<div class="finding"><h3>{a}</h3><p>{b}</p></div>' for a, b in p["steps"])
    rows = ""
    for r in p["comparison"]:
        value = f"{r['depth']:+.1f} cm" if sq else f"{r['late']:.1f}°"
        secondary = f"{r['hold']:.1f} s" if sq else f"{r['back']:.1f} cm"
        rows += f"""<tr><td>{r["group"]}</td><td>{r["feet"]:.1f} cm</td><td>{r["span"]:.1f} cm</td>
    <td>{r["knee"]:.1f}°</td><td>{value}</td><td>{secondary}</td><td>{r["score"]:.1f}</td></tr>"""
    detail = (
        "髋膝高差为髋中心减膝中心高度，负值表示髋较低。低位停留为杠铃在最低点上方 1.5 cm 内的时间。"
        if sq
        else "后段屈膝指下放全程 28% 后至最低点的额外屈膝量。髋后移按髋中心距起点的前后差估计。"
    )
    return (
        header("复测计划　/　" + escape(p["name"]), cat["name"])
        + f"""<div class="methodcopy testing">
 <h2>哪些变化需要再验证？</h2>{notes}
 <table><thead><tr><th>组别</th><th>站距</th><th>行程</th><th>底部膝屈</th><th>{"髋膝高差" if sq else "后段屈膝"}</th><th>{"低位停留" if sq else "髋后移"}</th><th>组均</th></tr></thead>{rows}</table>
 <p class="caption">站距按双踝距离估计，关键读数取各组中位数。{detail}</p>
 <h2>接下来的三周</h2>{steps}
 <div class="practice"><b>何时需要进一步检查</b><p>录像不足以判断长期体态、功能受限或肌肉力量。重复观察的目的是验证问题是否稳定。若有疼痛、麻木或明显无力，请先安全结束动作并寻求专业评估。</p></div>
 </div>"""
    )


def section(m, r):
    k = m["id"]
    tag = m["uid"] + "_" + str(r["num"])
    f = selected(r)
    status = r["outlook"]
    q = next(q for q in r["quality"] if q["key"] == r["focus"])
    issues = "　".join(x["label"] for x in r["quality"] if x["alert"]) or "未触发稳定提示"
    notes = q["evidence"] + ("局部受限。" if r["warn"] else "")
    label = "下放 %.2f s　 起身 %.2f s　 行程 %.1f cm" % (r["down"], r["up"], r["span"])
    lines = [("可保持", r["good"][0]), (status, notes), ("动作调整", r["cue"]), ("长期验证", r["long"])]
    details = "".join(
        '<div class="copy"><b>' + a + "</b><span>" + escape(b) + "</span></div>" for a, b in lines
    )
    return f'''<section id="{k}-{r["num"]}" class="rep {"hot" if r["events"] else ""}">
  <div class="rtitle"><b>第 {r["num"]} 次</b><strong>{r["score"]} <small>分</small></strong>
  <span>重算 {r["band"][0]}–{r["band"][1]} 分</span><span class="end">{label}</span></div>
  <div class="pics">{photo(tag + "a")}{photo(tag + "v")}</div>
  <div class="caption"><b>模型 {f / 30:.2f} 秒　{issues}</b><span>最低点原片时间　{r["times"][0]:.2f} / {r["times"][1]:.2f} 秒</span></div>
  {details}</section>'''


def groupReview(m):
    rows = ""
    for r in m["reps"]:
        rows += f"""<tr><td>{r["num"]}</td><td>{r["score"]}</td><td>{r["down"]:.2f} s</td><td>{r["up"]:.2f} s</td><td>{r["span"]} cm</td><td>{r["knee"][0]}° / {r["knee"][1]}°</td><td>{r["tr"]}°</td></tr>"""
    return f"""<div class="methodcopy last"><h3>本组放在一起看</h3><table>
 <tr><th>次数</th><th>分数</th><th>下放</th><th>起身</th><th>行程</th><th>左 / 右膝屈</th><th>前倾</th></tr>{rows}</table>
 <p>底部膝屈按站直约 0° 计算，躯干前倾由肩髋连线估计。本组行程中位数 {m["reps"][0]["refspan"]} cm，估计站距 {m["feet"]} cm，估计握距 {m["span"]} cm。</p>
 <p>{"机位附近有人保护，后方杠片短暂重叠，无法判断是否存在协助。" if m["i"] == 14 else "用同一个人的相似负荷与训练目的作比较。不要为了提高分数强行改变下放深度。"}</p></div>"""


def rules(cat):
    def specs(q):
        a, b = ("≥", "≤") if q["key"] == "hinge" else ("≤", "≥")
        return f"""<tr><th>{q["label"]}<br>{q["weight"]} 分</th><td>{q["explanation"]}</td>
   <td>{a} {q["good"]}{q["unit"]}</td><td>{b} {q["signal"]}{q["unit"]}</td><td>{b} {q["poor"]}{q["unit"]}</td></tr>"""

    links = (WEB / "lift_help.html").read_text().split("<ul>")[-1].split("</ul>")[0]
    return (
        header("评分与边界", cat["name"])
        + f"""<div class="methodcopy">
 <h2>这些分数能解释什么？</h2><p>本报告采用自定义的技术复核规则，没有经过临床或力量表现验证。每项从满分线到零分线线性递减，界外截断，六项相加取整。相同偏差也可能表现得很稳定。</p>
 <table><tr><th>分项</th><th>观察方法</th><th>满分</th><th>复核</th><th>零分</th></tr>{"".join(specs(q) for q in cat["rules"])}</table>
 <h3>重算范围与视觉提示</h3><p>同一次重复改变机位同步、链长、检测器组合、机位权重、摄像机标定和跨组修正。十种结果都越过提示线，并通过方向或可见度检查，才标红。绿色表示该时刻没有稳定复核提示，灰色表示边界或观测受限。</p>
 <p>颜色关联相关动作与肌群，不是对肌肉出力的测量。髋膝运动与杠铃对髋、膝的简化杠重力矩只作参考，忽略了身体自重、加速度、左右实际分担与地面反作用力。没有实测肌电、真实负重或医学诊断。</p>
 <h3>拍摄和建模限制</h3><p>绝对尺度假设杠长 2.20 米、大片直径 45 厘米，并参考大致身高。衣物遮挡使髋膝中心难以直接辨认。重算范围不是统计置信区间，细小差异应优先回到实拍核对。完整抽查见「建模与精度说明」。</p>
 <h3>运动原理参考</h3><ul>{links}</ul><p>资料仅供理解训练与测量原理，并不验证本工具的评分界线。</p></div>"""
    )


def build(cat):
    sq = cat["code"] == "s"
    name = cat["name"]
    pages = [("front", front(cat))]
    for code, subject in cat["people"].items():
        pages.append((code, overview(cat, code)))
        pages.append((code + "plan", plan(cat, code)))
        for k, m in cat["sets"].items():
            if not k.startswith(code):
                continue
            for j in range(0, len(m["reps"]), 2):
                h = header(
                    escape(subject["name"]) + "　/　" + name + "　/　第 " + str(m["set"]) + " 组",
                    f"原视频 {m['i']:02d}　·　组均 {m['avg']:.1f} 分",
                )
                h += "".join(section(m, r) for r in m["reps"][j : j + 2])
                if j == len(m["reps"]) - 1:
                    h += groupReview(m)
                pages.append(("pg" + k + str(j), h))
    pages.append(("rules", rules(cat)))
    body = ""
    for i, (id_, page) in enumerate(pages):
        target = id_[2] if id_.startswith("pg") else id_[0] if id_.endswith("plan") else "front"
        body += f'''<article id="{id_}">{page}<footer><a href="#{target}">返回总览</a>
  <span>颜色用于动作复核，不能直接判断肌肉发力</span><b>{i + 1:02d} / {len(pages)}</b></footer></article>'''
    css = (WEB / "muscle_print.css").read_text() + (WEB / "lift_print.css").read_text().rstrip() + "\n\n"
    stem = O / (name + "_逐次复盘")
    stem.with_suffix(
        ".html"
    ).write_text(f'''<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8"><title>{name} · {cat["total"]} 次动作复盘</title>
 <style>{css}</style></head><body class="{"squat" if sq else "rdl"}">{body}</body></html>''')
    return stem, len(pages)


def main():
    with sync_playwright() as pw:
        b = pw.chromium.launch(channel="chrome", headless=True, args=["--disable-background-networking"])
        for k in sys.argv[1:] or ["s", "d"]:
            stem, n = build(C[k])
            benchprint.OUTPUT = stem
            benchprint.ROOT = O
            benchprint.print_book(b, n)
            print(k, n, stem.with_suffix(".pdf").stat().st_size, flush=True)
        b.close()


if __name__ == "__main__":
    main()
