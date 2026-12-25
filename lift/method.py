"""Build an auditable note with per-clip time mapping and image-based validation results."""

from base import *
from exporter import sheetcsv
from html import escape
import csv


def table(columns, rows):
    return (
        '<div class="scroll"><table><thead><tr>'
        + "".join("<th>" + str(x) + "</th>" for x in columns)
        + "</tr></thead><tbody>"
        + "".join("<tr>" + "".join("<td>" + str(x) + "</td>" for x in row) + "</tr>" for row in rows)
        + "</tbody></table></div>"
    )


def pct(x):
    return [f"{v:.1f}" for v in np.percentile(x, [50, 90])]


def links(online, k, key):
    path = (
        ("squat.html" if k == "s" else "deadlift.html")
        if online
        else ("深蹲" if k == "s" else "罗马尼亚硬拉") + "_肌群分析.html"
    )
    return ("../" if online else "") + path + "#" + key


def write(online):
    catalog = load(OUT / "分析索引.json")
    scenes = sorted((m for c in catalog.values() for m in c["sets"].values()), key=lambda x: x["i"])
    sync = load(D / "syncVisual.json")
    timings = []
    data = []
    for m in scenes:
        i = m["i"]
        tag = m["uid"]
        row = sync[str(i)]
        stream = np.load(D / f"pairs{i:02d}.npz")
        pts = stream["pts"]
        dt = row["dt"]
        label = "深蹲" if i > 10 else "罗马尼亚硬拉"
        xtext = f"{m['athlete']} · {label} {m['set']}"
        p90 = float(np.percentile(abs(np.array(row["timing_variations"])) * 1000, 90))
        assert len(row["pk1"]) == len(row["pk2"]) == len(m["reps"])
        line = [
            f"{i:02d}",
            f'<a href="{links(online, tag[0], m["id"])}">{escape(xtext)}</a>',
            len(m["reps"]),
            m["n"],
            f"{pts[0, 0]:.2f}–{pts[-1, 0]:.2f}",
            f"{pts[0, 1]:.2f}–{pts[-1, 1]:.2f}",
            f"{dt:+.3f}",
            f"{p90:.0f}",
        ]
        timings.append(line)
        data.append(
            [
                i,
                m["athlete"],
                label,
                m["set"],
                len(m["reps"]),
                m["n"],
                *np.round(pts[0], 4),
                *np.round(pts[-1], 4),
                round(dt, 4),
                round(p90, 2),
                round(float(np.max(abs(stream["res"]))) * 1000, 3),
                m["span"],
                m["feet"],
                m["avg"],
            ]
        )
    sheetcsv(
        OUT / "方法/机位同步与组别.csv",
        [
            [
                "编号",
                "训练者",
                "动作",
                "个人组别",
                "次数",
                "帧数",
                "机位1起点",
                "机位2起点",
                "机位1终点",
                "机位2终点",
                "2减1_秒",
                "局部时间变化P90_ms",
                "前机位最近帧量化差最大_ms",
                "握距估计_cm",
                "站距估计_cm",
                "技术分均值",
            ],
            *data,
        ],
    )
    groups = table(
        ["编号", "回放", "次数", "帧数", "正面区间 / s", "侧后区间 / s", "偏移 / s", "局部 P90 / ms"],
        timings,
    )
    var = table(["试验", "关节中位 / px", "关节 P90 / px", "膝点中位 / px", "肘点中位 / px"], compare())
    with (OUT / "方法/独立抽查.csv").open(encoding="utf-8-sig") as f:
        pts = list(csv.reader(f))[1:]
    hold = []
    for mark in ["杠端侧后", "左膝正面", "左膝侧后", "左肘侧后"]:
        x = [float(row[-1]) for row in pts if row[3] == mark]
        hold.append([mark, len(x), *pct(x), f"{max(x):.1f}"])
    extra = table(["单独抽查的部位", "点数", "中位 / px", "P90 / px", "最大 / px"], hold)
    with (OUT / "方法/低位与起身抽查.csv").open(encoding="utf-8-sig") as f:
        other = list(csv.reader(f))[1:]
    sampled = []
    for phase in ["低位附近", "起身"]:
        for label in ["杠端侧后", "左膝正面", "左膝侧后", "左肘侧后"]:
            x = [float(r[-1]) for r in other if r[2] == phase and r[6] == label]
            sampled.append([phase, label, len(x), *pct(x), f"{max(x):.1f}"])
    after = table(["时段", "部位", "点数", "中位 / px", "P90 / px", "最大 / px"], sampled)
    aggregated = []
    for label in ["杠端侧后", "左膝正面", "左膝侧后", "左肘侧后"]:
        dist = [float(r[-1]) for r in pts + other if r[-6] == label]
        aggregated.append([label, len(dist), *pct(dist), f"{max(dist):.1f}"])
    combined = table(["三个时段合并", "点数", "中位 / px", "P90 / px", "最大 / px"], aggregated)
    files = [
        ("下放", "hold", "独立抽查"),
        ("低位与起身", "checks", "低位与起身抽查"),
        ("方案比较", "comparison", "方案比较抽帧"),
        ("同步明细", "times", "机位同步与组别"),
    ]
    download = "　".join(
        f'<a download href="{route if online else "方法/" + local}.csv">{title} CSV</a>'
        for title, route, local in files
    )
    overview = "review.html" if online else "打开训练复盘.html"
    rows = np.loadtxt(R / "final-compare.csv", delimiter=",")
    types = ["正面右膝", "正面左膝", "侧后左膝", "侧后左肘", "近端孔心", "远片中心"]
    raw = []
    for idx, g, k, err, dx, dy, u, v, x, y in rows:
        f = load(N / f"grid{int(g)}.json")[str(int(idx))]
        raw.append([int(idx), int(g) + 1, types[int(k)], *np.round(f["t"], 5), u, v, x, y, err])
    sheetcsv(
        OUT / "方法/方案比较抽帧.csv",
        [
            [
                "编号",
                "抽查轮次",
                "标记",
                "原片1秒",
                "原片2秒",
                "参考x",
                "参考y",
                "回投x",
                "回投y",
                "差距_px",
            ],
            *raw,
        ],
    )
    base = np.loadtxt(R / "final-metrics.csv", delimiter=",")
    old, new = np.median(base[:, :2], axis=0)
    vals = []
    for j in range(1, 16):
        z = np.load(D / f"variant{j:02d}.npz")
        a = load(D / ("motion-" + code(j) + ".json"))
        vals.append(np.column_stack([a["barSpread"], a["hipSpread"], a["kneeSpread"]]))
    spread = np.percentile(np.concatenate(vals), [50, 90], axis=0)
    hist = table(
        ["10 种拟合相对定稿的最大差", "中位数", "P90"],
        [
            [case, f"{spread[0, k]:.1f} {unit}", f"{spread[1, k]:.1f} {unit}"]
            for k, (case, unit) in enumerate([("杠心位置", "mm"), ("髋屈角", "°"), ("膝屈角", "°")])
        ],
    )
    references = (C / "web/lift_help.html").read_text().split("<ul>")[-1].split("</ul>")[0]
    text = f'''<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="no-referrer"><meta name="robots" content="noindex,nofollow,noarchive">
<title>双机位建模 · 同步和精度说明</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#f1f5f3;color:#17352e;font:16px/1.75 "PingFang SC","Microsoft YaHei",sans-serif;font-variant-numeric:tabular-nums}}
main,nav{{max-width:1090px;margin:auto;padding:24px 34px}}nav{{display:flex;gap:25px}}header{{background:#103e35}}header a{{color:white}}
h1{{font-size:clamp(25px,4vw,36px);line-height:1.36}}h2{{font-size:21px;margin:0 0 13px}}section{{background:white;padding:24px 32px;margin:18px 0;border:1px solid #d3dfdb;border-radius:14px}}
a{{color:#016b50;text-underline-offset:4px}}p{{margin:7px 0 13px;color:#35514b}}.scroll{{overflow:auto;margin-top:13px}}
table{{width:100%;text-align:left;font-size:14px;white-space:nowrap;border-collapse:collapse}}td,th{{padding:8px 10px;border-bottom:1px solid #e3e9e7}}th{{background:#e7f4ee}}
.call{{border-left:4px solid #138965;padding:12px 16px;background:#e4f3ea;color:#153f33}}small{{font-size:14px;color:#466257}}
@media(max-width:620px){{main,nav{{padding:13px}}section{{padding:17px 13px}}nav{{gap:16px}}ul{{padding-left:20px}}}}
</style></head><body><header><nav><a href="{links(online, "d", "z1-1")}">罗马尼亚硬拉</a><a href="{links(online, "s", "z1-1")}">深蹲</a></nav></header><main>
<h1>双机位是怎样对齐的？</h1><p><a href="{overview}">查看 15 组动作总览和速览视频</a></p>
<p>30 条原片，15 组，117 次动作。定稿共有 16,305 帧。画面中没有校准板、外部三维动捕或精确测力设备。</p>
<div class="call">这里的像素误差表示模型投回原画面后，与人工读点之间的距离。不能将像素数直接换算成现实中的厘米精度。髋中心、脚掌接触和脊柱细节尤其需要谨慎。</div>
<section><h2>分组和同步</h2>
<p>文件按数字顺序配对。每组从稳定站立开始，完整下降、换向和恢复至高位算一次，去掉未完成的取杠、放回和走动。1–10 号取到 81 次罗马尼亚硬拉，11–15 号取到 36 次深蹲。</p>
<p>先比较音频，再以正面杠身与侧后方杆端的连续起落对齐。部分文件的音轨偏移与画面明显矛盾，所以音轨未用于最终时刻。对齐前用关节和杠铃时序限制粗搜索，之后通过不同视角的运动曲线复核，15 组的两个窗口均能找到相同数量的周期。这不是外部同步信号验证。</p>
<p>偏移等于侧后机位时间减正面机位时间。局部 P90 是重新用每次低点附近约 2.5 秒画面估计偏移，与整组偏移的差值绝对值第 90 百分位。低位停留可能使两路观察的单个最低点有偏差。</p>
{groups}
<p>按第二路约 29.97 帧每秒的真实时间戳连续选帧，第一路约 60 帧每秒取最近对应帧，时间取整的最大差为 8.34 毫秒。发布版统一以 30 帧每秒播放。这项取整差不含同步估计误差。</p></section>
<section><h2>三维标定与关节求解</h2>
<p>以木台边缘、横向拼缝、立柱、静止和移动杠铃建立五套参考相机状态。用背景跟踪校正机位变化。视频 02 的侧后机位在拍摄中移动，使用连续变换。视频 14 侧后方有保护者，部分杠片被挡。</p>
<p>假定杠铃长 2.20 米、大片直径约 45 厘米，身高为粗略参考。杠铃装片形状只按画面示意，未读取总负重。以杠身直线、两侧卡环、近端孔、片心和深蹲杠身纹理联合求解刚体轨迹。离地高度按训练台面计算。</p>
<p>分别用 RTMW 与 RTMPose-X 识别关键点。定稿使用 RTMW 原图和翻转裁切观测，第二模型用于比较与敏感性检查。先直接三角测量，再联合拟合两路投影、肢段长度、双脚位置、握杠约束和时间连续性。同一人的其他组用于估计重复出现的肩部与骨盆纵向检测差异。此项校正有助于稳定估算，不代表获得髋中心真值。</p>
<p>坐标单位为米。原点在本组双踝中点的地面投影附近，X 轴正向为本人左侧，Y 轴向上，Z 轴向前。膝屈与髋屈以站直约 0° 为参照。躯干角是肩髋连线相对竖直方向的前倾角，不能读出逐节脊柱位置。</p></section>
<section><h2>不同方法怎样比较</h2>
<p>在 720 × 1280 竖直画面上，先从不叠加骨架的裁片人工读点。首轮每组两帧，共 120 个关节标记和 52 个器械标记。关节包括双膝、侧后可见膝和肘，衣物可能遮挡膝中心。这批数据用于比较方案，不作为独立测试。</p>
{var}
<p>直接三角测量只按相交射线还原，可能产生手臂和腿长跳动。原始与受约束的腿长变异系数中位数分别约为 {old:.2f}% 与 {new:.2f}%。骨长稳定是约束带来的内部一致性结果，不证明定位更接近真实关节。定稿并非每一个像素指标都最小，选用时同时考虑了自然运动、重算稳定性和可见关节点。</p></section>
<section><h2>定稿后另外抽查</h2>
<p>锁定参数后每组另取一个下放时刻，避开前次标记和动态杠铃标定采样点。先看没有拟合线的图像，标出清楚可辨的左膝、左肘和器械近端，共 {len(pts)} 点。膝部被短裤或横杆遮挡、无法辨认的点未计入。抽样量有限且集中在下放阶段，不代表整组最差误差。</p>
{extra}<p>同一画面也用于生成自动关键点。此处人工标记没有进入拟合。人工读点本身有主观误差，未验证站姿的医学异常、肌肉力量或损伤风险。</p></section>
<section><h2>低位与起身的画面对照</h2>
<p>另外在每组中段的一次低位附近和最后一次起身各看一帧。抽样来自高清同步视频，按裁切位置还原到 720 × 1280 的画面坐标，避开标定用的杆身采样时刻。先从无骨架裁片读出可见位置，再与同一帧的三维点回投比较。30 帧中读到 {len(other)} 个点，短裤、横杆和画面边缘遮挡的点未计入。</p>
{after}
<p>把上述两次抽查合并，共 45 个时刻、{len(other) + len(pts)} 个可见标记。下表按可见点统计。每人每组的可见点数量不同，关节位置有主观读点误差。这些数据未回用于优化或评分。每组只抽了三个时刻，不能代表 117 次动作全程的每一帧。</p>
{combined}
<p>杠端轮廓比膝关节中心更容易确认。正面膝部读数受到衣物、角度和遮挡的影响。深蹲看膝部轨迹时，优先比较同组多次动作，并同时查看两路实拍。测量细节可下载下方表格。</p>
<p>{download}</p></section>
<section><h2>重算是否改变判断</h2>
<p>定稿加九种变化，分别尝试正负一帧同步、上肢与下肢总链长各正负一厘米、额外的人体识别器、提高单一路观测的权重、仅静态相机标定和不采用跨组校正。每帧先计算相对定稿的最大变化量，再汇总整批分位数。</p>{hist}
<p>十种拟合都越过复核线并通过对应的方向或可见度检查才标红。灰色说明参数或局部判断受限，绿色只说明有关规则没有稳定越线。指标、阈值和权重详见各项目的「评分依据」，是自定义技术分，不具备临床验证。</p></section>
<section><h2>肌群、曲线与证据</h2>
<p>用髋膝角和躯干角度驱动四组双侧肌肉表面示意。用每千克杠铃质量按假设分担的竖直重力乘对应前后力臂，显示杠铃对髋膝的简化外力矩绝对值。未计身体自重、加速度、实际左右分担和地面反力。肌群不一定按某个力矩比例发力。</p>
<p>未记录肌电。录像无法确认某块肌肉是否发力、是否长期存在体态问题，或保护者是否施力。出现不适时请安全停下，并由专业人员评估。</p>
<ul>{references}</ul><small>以上资料用于动作原理与测量边界，不为本工具的评分阈值背书。</small></section>
</main></body></html>'''
    path = (W / "站点/lower/method.html") if online else (OUT / "建模与精度说明.html")
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_text(text)


def compare():
    rows = []
    for tag, caption in [
        ("triangulation", "直接三角测量"),
        ("trial", "单次识别与骨长约束"),
        ("both", "双裁切约束求解"),
        ("second", "第二模型替换身体点"),
        ("fusion", "两种模型融合"),
        ("untuned", "加入正面中线约束"),
        ("final", "纵向偏差修正与肘部优化"),
    ]:
        data = np.loadtxt(R / f"{tag}-compare.csv", delimiter=",")
        rows.append(
            [
                caption,
                *pct(data[data[:, 2] < 4, 3]),
                *["%.1f" % np.median(data[sel, 3]) for sel in [data[:, 2] < 3, data[:, 2] == 3]],
            ]
        )
    return rows


if __name__ == "__main__":
    write(False)
    write(True)
