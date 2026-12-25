"""Factual, per-cycle training notes and follow-up tests. No diagnosis from images."""

from quality import *
from exporter import title, sheetcsv
from statistics import median
from finalfit import config

# A cue and an alternative explanation for each observable action.
DESC = {
    "hinge": (
        "推髋路径",
        "向后找髋的位置，先让髋部离开身体正下方，手臂自然下垂。下放到能稳定控制的位置就返回。",
        "站距、持杠起点、腿后侧的拉伸感和训练目的都会影响后移距离。",
        "用徒手髋铰链或轻负荷靠墙后移练习，逐渐找出能控制的范围。若屈髋一直受限或疼痛，再请专业人员评估髋活动度。",
    ),
    "late": (
        "下放后段继续屈膝",
        "起始先让膝微屈，随后把髋向后送。若杠到小腿前还需要明显下蹲，试着提前结束下放，保持膝部自然，不要锁膝。",
        "为了追求更低的杠高、站距变化，或改做常规硬拉，都可能增加屈膝。视频无法确认腘绳肌是否紧张。",
        "用轻杠练习在膝下不同位置短暂停顿。比较膝角和髋后移，先稳定动作再增加幅度。若轻负荷下也不易控制，可评估髋屈与骨盆控制。",
    ),
    "near": (
        "杠铃与小腿的前后关系",
        "让杠铃沿大腿向下走。髋部继续向后，手臂自然伸直，让杠贴近腿部轨迹，无需刮擦膝盖或小腿。",
        "站位、起杠位置、握距和拍摄透视都能改变这段距离。不能单凭它判断背阔肌无力。",
        "用固定侧面机位做轻重量分段硬拉，在杠过膝时短暂停顿。比较同等行程下的间距和杠路，必要时由教练检查肩带和躯干控制。",
    ),
    "side": (
        "杠心左右移动",
        "核对握距标记和双脚支撑。下放与起身都把杠保持在身体中线附近，避免在底部临时换握或左右扭动。",
        "站位偏移、持杠习惯、两侧握距和相机转动都会影响横移，不能据此定位哪侧力量不足。",
        "保持脚位和握距，用较轻负荷正面复拍。比较第一与末次的横移方向。若多日总向同侧偏，再评估左右髋活动与支撑控制。",
    ),
    "level": (
        "杠身两端高度",
        "确认两边装片和握距一致。离架后先稳住杠，换向时让两端一起移动，不要在负重中挪手。",
        "机位转动、端部出画、起始握距或杠在背上的放置方式均会影响读数。",
        "正对杠中心固定镜头，先用空杆比较左右端高度，再观察平时可控重量。若持续同向倾斜，可请教练复核站位和握持。",
    ),
    "rom": (
        "下放行程变化",
        "先稳定起始高点，按同一训练目标下放。利用舒适可控的范围换向，不为凑行程而硬压到底。",
        "刻意改变深度、出杠后尚未站稳或组末策略变化都能改变行程。",
        "用同一机位记录起始高度与最低点。先在轻负荷下做可重复的幅度，若活动范围长时间明显受限再进一步评估。",
    ),
    "path": (
        "起身时膝向内变化",
        "保持脚掌稳定接触地面。起身时让膝盖大致沿脚尖方向移动，不强行把膝盖向外顶。",
        "站距、脚尖朝向、髋踝活动范围以及遮挡都可能改变膝的投影，不能由这一个量诊断膝外翻或臀肌无力。",
        "固定足位做轻负荷停顿深蹲，分别比较下放与起身时同一高度的膝轨迹。若多日总在同侧且伴不适，请评估髋踝活动与单腿支撑控制。",
    ),
    "rise": (
        "起身初段前倾增加",
        "接近底部时稳住躯干，起身先让肩和髋一起向上，不必刻意挺直身体。若髋先抬起明显，减轻负荷再试。",
        "杠位、躯干和腿的比例、速度策略、髋膝伸展配合都会影响前倾。肩髋连线不能反映腰椎逐节姿态。",
        "较轻负荷做可控下降与短暂停顿，比较起身前段肩和髋的同步性。若减重后仍经常出现，再由教练观察踝背屈和髋膝协调。",
    ),
    "stack": (
        "杠路与足部支撑",
        "固定足位并均匀踩实脚掌，保持上背支撑，让杠在可控的足部上方升降。不要为了追一条直线而突然改变躯干角度。",
        "脚尖方向、杠在背上的位置、相机透视与体段比例都会改变杠路。这里没有测量足底压力。",
        "同一侧面机位记录轻重两组。先比较足部和杠心相对位置，再单独调整站距或脚尖角度。持续受限时请评估踝背屈及髋活动。",
    ),
    "drift": (
        "髋中心横移",
        "在稳定脚位下，让两侧髋一同下降和起身，避免向一只脚突然偏移。不要强迫左右脚完全平行。",
        "脚位差异、躯干旋转、衣物遮挡和站距都可能影响髋中心估计，不能据此判断骨盆错位或长短腿。",
        "在固定正面对比徒手与轻负荷深蹲，分别记录左右偏移。若多日、同一侧、不同负荷下仍复现，再评估双侧髋踝活动和支撑能力。",
    ),
}


def side(index):
    return "左" if index == 0 else "右"


def line(rep, m):
    k, v = m["key"], m["v"]
    tag, cue, cause, long = DESC[k]
    if k == "hinge":
        evidence = f"髋中心向后约 {rep['back']:.1f} cm，相当于估计大腿长的 {v:.0f}%。"
        good = f"髋部后移约 {rep['back']:.1f} cm，能看到明确的髋铰链。"
    elif k == "late":
        l, r = rep["travel"]
        evidence = f"下放 28% 后双膝平均又屈了 {v:.1f}°，左 {l:.1f}°、右 {r:.1f}°。"
        good = f"后段平均屈膝变化 {v:.1f}°，膝部角度相对稳定。"
    elif k == "near":
        evidence = f"过膝后杠轴到小腿中心线的前后差约 {v:.1f} cm，包含小腿厚度。"
        good = f"杠过膝后与小腿中心线的前后差约 {v:.1f} cm，杠路较贴近腿部。"
    elif k == "side":
        evidence = f"杠心相对起止高点参考线的横移约 {v:.1f} cm，观察左右位置是否一同变化。"
        good = f"杠心横移约 {v:.1f} cm，左右位置相对稳定。"
    elif k == "level":
        evidence = f"约九成画面内杠身倾角不超过 {v:.1f}°。再看两端换向是否同步。"
        good = f"约九成画面内杠身倾角不超过 {v:.1f}°，两端高度较接近。"
    elif k == "rom":
        tag = "行程比组内典型值" + ("短" if rep["span"] < rep["refspan"] else "长")
        evidence = f"本次行程 {rep['span']:.1f} cm，组内中位 {rep['refspan']:.1f} cm，相差 {v:.1f}%。"
        good = f"本次行程 {rep['span']:.1f} cm，与本组中位数相差 {v:.1f}%，重复性较好。"
    elif k == "path":
        s = side(int(np.argmax(rep["path"])))
        tag = s + "膝起身时更靠内"
        evidence = f"同一相对杠高，起身时{s}膝比下放时更靠近髋中线约 {v:.1f} cm。"
        cue = f"留意{s}脚的足跟和前脚掌都踩实。起身时让{s}膝顺着脚尖方向走，不强行外推。"
        good = f"相同相对杠高下，膝部向内变化约 {v:.1f} cm，下放和起身的路线较接近。"
    elif k == "rise":
        evidence = f"底部肩髋连线前倾约 {rep['tr']:.1f}°，起身前段又增加约 {v:.1f}°。"
        good = f"从底部起身时前倾最多增加 {v:.1f}°，肩髋上升较协调。"
    elif k == "stack":
        direction = "前" if rep["signedBalance"] > 0 else "后"
        tag = f"杠心相对足中偏{direction}"
        evidence = f"相对估计足中区域，杠心前后偏差约 {v:.1f} cm，最大偏差出现在{direction}侧。"
        good = f"杠心离足中参考点的前后差约 {v:.1f} cm，杠路较集中。"
    else:
        direction = "左" if rep["direction"] > 0 else "右"
        tag = "髋中心偏向" + direction + "侧"
        evidence = f"髋中心横移约 {v:.1f} cm，偏移最大时朝{direction}侧。请结合正面录像复核。"
        good = f"髋中心相对双脚的横移约 {v:.1f} cm，左右偏移较小。"
    m.update(title=tag, evidence=evidence, cue=cue, cause=cause, long=long, praise=good)


def review_set(meta, related):
    reps = meta["reps"]
    i = meta["i"]
    early = median(r["up"] for r in reps[: max(2, len(reps) // 2)])
    for r in reps:
        bits = r["quality"]
        for q in bits:
            line(r, q)
        positives = [q for q in bits if q["frac"] >= 0.74 and not q["alert"]]
        positives.sort(key=lambda q: (-q["frac"], q["borderline"]))
        r["good"] = [q["praise"] for q in positives[:2]] or [
            f"可辨认下放与返回站立位的完整过程，杠心行程 {r['span']:.1f} cm。"
        ]
        weights = {q.key: q.weight for q in rules(i)}
        main = max(bits, key=lambda q: (q["alert"], (1 - q["frac"]) * weights[q["key"]]))
        r["focus"] = main["key"]
        r["seek"] = main["f"]
        if main["alert"]:
            outlook = "优先复核"
            head = main["title"]
            obs = main["evidence"]
        elif main["borderline"]:
            outlook = "临界观察"
            head = "复拍核对" + main["label"]
            obs = main["evidence"] + "不同重算或可见度条件下，证据不足以稳定标红。"
        else:
            outlook = "维持与微调"
            head = "留意" + main["label"]
            obs = main["evidence"] + "未触发稳定提示，可用作细节练习。"
        r.update(
            outlook=outlook,
            headline=head,
            check=obs,
            cue=main["cue"],
            long=main["long"],
            cause=main["cause"],
        )
        count = sum(
            any(m["key"] == main["key"] and m["alert"] for m in row["quality"]) for _, row in related
        )
        groups = set(
            k for k, b in related if any(q["key"] == main["key"] and q["alert"] for q in b["quality"])
        )
        r["recurrence"] = (
            f"本人的同一动作共 {len(related)} 次，{count} 次触发{main['label']}复核，涉及 {len(groups)} 组。"
            + ("可在相同条件下跨训练日复测。" if len(groups) > 1 else "暂不能认定为长期模式。")
        )
        change = (r["up"] / early - 1) * 100
        r["tempo"] = f"本次起身 {r['up']:.2f} 秒，前半组中位 {early:.2f} 秒。" + (
            "耗时增加超过四分之一，可留意组末节奏。" if change >= 25 else "用时单独记录，不影响分数。"
        )
        r["speedDiff"] = round(change)
        r["target"] = (
            "这次有明显的髋屈伸，符合罗马尼亚硬拉的主要运动方向。"
            if i <= 10
            else "髋、膝共同屈伸，符合深蹲的主要运动方向。"
        )
        if r["events"]:
            r["target"] += main["label"] + "值得回看，不能由此判断某块肌肉代偿。"
        else:
            r["target"] += "实际肌肉出力需要另行测量。"


def profile(id, mm):
    sets = [m for m in mm.values() if m["person"] == id]
    pairs = [(m["id"], r) for m in sets for r in m["reps"]]
    for m in sets:
        review_set(m, pairs)
    sq = sets[0]["i"] >= 11
    clips = []
    for spec in rules(sets[0]["i"]):
        instances = [
            (k, r) for k, r in pairs if any(q["key"] == spec.key and q["alert"] for q in r["quality"])
        ]
        if not instances:
            continue
        specific = ""
        if spec.key == "path":
            left = sum(r["path"][0] > r["path"][1] for _, r in instances)
            specific = f"较明显的一侧为左膝 {left} 次、右膝 {len(instances) - left} 次。"
        if spec.key == "drift":
            left = sum(r["direction"] > 0 for _, r in instances)
            specific = f"向本人左侧 {left} 次、右侧 {len(instances) - left} 次。"
        clips.append(
            dict(
                key=spec.key,
                label=spec.label,
                n=len(instances),
                total=len(pairs),
                groups=len(set(k for k, _ in instances)),
                clips=[[k, r["num"]] for k, r in instances],
                direction=specific,
                explain=DESC[spec.key][2],
                plan=DESC[spec.key][3],
            )
        )
    clips.sort(key=lambda q: -q["n"])
    comparison = []
    observations = []
    for m in sets:
        rs = m["reps"]

        def med(f):
            return round(float(median(f(x) for x in rs)), 1)

        comparison.append(
            dict(
                group=m["set"],
                count=len(rs),
                feet=m["feet"],
                span=med(lambda r: r["span"]),
                knee=med(lambda r: np.mean(r["knee"])),
                depth=med(lambda r: r["depth"]),
                late=med(lambda r: np.mean(r["travel"])),
                back=med(lambda r: r["back"]),
                near=med(lambda r: np.mean(r["near"])),
                tr=med(lambda r: r["tr"]),
                hold=med(lambda r: r["lowTime"]),
                change=rs[-1]["speedDiff"],
                score=m["avg"],
            )
        )
    if clips:
        c = clips[0]
        observations.append(
            f"最常见的复核项为{c['label']}，出现在 {c['groups']} 组的 {c['n']} 次里。{c['direction']}"
        )
    if sq:
        deepest = min(comparison, key=lambda z: z["depth"])
        slow = max(comparison, key=lambda z: z["hold"])
        observations.append(
            f"第 {deepest['group']} 组底部的髋中心相对膝中心高度中位为 {deepest['depth']:+.1f} cm。关节中心是估计值，不据此裁定比赛深度。"
        )
        observations.append(
            f"第 {slow['group']} 组在最低点上方 1.5 cm 内的停留中位约 {slow['hold']:.1f} 秒。停顿可能是刻意安排，不扣分。"
        )
        if any(m["i"] == 14 for m in sets):
            observations.append(
                "第 2 组有人靠近保护，远侧杠片有遮挡。此处统计动作周期，不判定是否独力完成。"
            )
    else:
        late = max(comparison, key=lambda x: x["late"])
        near = max(comparison, key=lambda x: x["near"])
        observations.append(
            f"第 {late['group']} 组下放后段的额外屈膝中位约 {late['late']:.1f}°。第 {near['group']} 组的杠轴与小腿中心线前后差中位约 {near['near']:.1f} cm。"
        )
        observations.append(
            "空杆与装片时的目标行程可能不同。对照时优先比较相同负荷和相同训练目的，不以是否碰地判断。"
        )
    first = clips[0]["key"] if clips else ("rise" if sq else "hinge")
    second = clips[1]["key"] if len(clips) > 1 else ("stack" if sq else "near")
    steps = [
        (
            "第 1 周　固定条件",
            "同一双鞋、机位、可控的轻负荷和训练目标，记录站距、握距与主观感受。"
            + (
                "先在有保护的环境确认足位与放杠位置，避免从极限重量开始。"
                if sq
                else "先徒手确认髋部能向后走，试到大腿后侧出现适当张力、躯干仍可控的位置。"
            ),
        ),
        ("第 2 周　一次只改一项", DESC[first][1] + "先比较动作改变前后的录像，再决定是否保留这个调整。"),
        (
            "第 3 周起　同条件复测",
            DESC[second][3] + "记录同一偏差是否在不同训练日、相近条件下继续出现。",
        ),
    ]
    return dict(
        name=sets[0]["athlete"],
        n=len(pairs),
        count=len(pairs),
        mean=nums(np.mean([r["score"] for _, r in pairs])),
        alerts=clips,
        comparison=comparison,
        observations=observations,
        steps=steps,
        slower=sum(r["change"] >= 25 for r in comparison),
        comparable=len(sets),
        shifts=[r["change"] for r in comparison],
        medianBand=nums(median(r["band"][1] - r["band"][0] for _, r in pairs)),
    )


def make():
    sets = load(D / "lift-index.json")
    groups = {}
    table = [
        [
            "项目",
            "对象",
            "个人组别",
            "视频编号",
            "重复",
            "技术参考分",
            "敏感性最低分",
            "敏感性最高分",
            "核对状态",
            "起始帧",
            "最低帧",
            "结束帧",
            "机位1最低秒",
            "机位2最低秒",
            "复核模型秒",
            "下放秒",
            "起身秒",
            "行程_cm",
            "最低区间秒",
            "最低点左髋屈_度",
            "最低点右髋屈_度",
            "最低点左膝屈_度",
            "最低点右膝屈_度",
            "最低点躯干前倾_度",
            "髋后移_cm",
            "髋相对膝高度_cm",
            "红色提示",
            "肌群关系",
            "可保持",
            "复核说明",
            "当下怎么调",
            "其他解释",
            "长期方向",
            "重复模式",
            "影像限制",
            *config(),
        ]
    ]
    detail = [
        [
            "视频编号",
            "次数",
            "评分项",
            "观测值",
            "单位",
            "最大权重",
            "实际得分",
            "复核范围下限",
            "复核范围上限",
            "稳定复核",
            "临界",
            "定位时间秒",
            "证据",
            "下次调整",
            "长期验证",
        ]
    ]
    for activity in "ds":
        selected = {k[1:]: v for k, v in sets.items() if k[0] == activity}
        people = {p: profile(p, selected) for p in "zc"}
        first = list(selected.values())[0]
        per = [table[0]]
        for k, m in selected.items():
            i = m["i"]
            for r in m["reps"]:
                row = [
                    m["exercise"],
                    m["athlete"],
                    m["set"],
                    i,
                    r["num"],
                    r["score"],
                    *r["band"],
                    r["status"],
                    r["lo"],
                    r["b"],
                    r["hi"],
                    *r["times"],
                    round(r["seek"] / 30, 3),
                    r["down"],
                    r["up"],
                    r["span"],
                    r["lowTime"],
                    *r["hip"],
                    *r["knee"],
                    r["tr"],
                    r["back"],
                    r["depth"],
                    "、".join(x["label"] for x in r["quality"] if x["alert"]),
                    r["target"],
                    " ".join(r["good"]),
                    r["check"],
                    r["cue"],
                    r["cause"],
                    r["long"],
                    r["recurrence"],
                    " ".join(r["warn"]),
                    *r["variants"],
                ]
                assert len(row) == len(table[0])
                table.append(row)
                per.append(row)
                for q, w in zip(r["quality"], rules(i)):
                    detail.append(
                        [
                            i,
                            r["num"],
                            q["label"],
                            q["v"],
                            w.unit,
                            w.weight,
                            nums(w.weight * q["frac"], 2),
                            *q["span"],
                            int(q["alert"]),
                            int(q["borderline"]),
                            round(q["f"] / 30, 3),
                            q["evidence"],
                            q["cue"],
                            q["long"],
                        ]
                    )
        cat = dict(
            sets=selected,
            people=people,
            rules=[asdict(r) for r in rules(first["i"])],
            variants=config(),
            muscles=muscles,
            maxSignal=[1.9, 145, 1.25, 90],
            labels=labels,
            units=units,
            name=first["exercise"],
            code=activity,
            total=len(per) - 1,
        )
        groups[activity] = cat
        sheetcsv(OUT / (cat["name"] + "_逐次评分.csv"), per)
        dump(D / ("catalog-" + activity + ".json"), cat)
    sheetcsv(OUT / "117次动作评分与建议.csv", table)
    sheetcsv(OUT / "702项评分明细.csv", detail)
    dump(OUT / "分析索引.json", groups)
    assert len(table) == 118 and len(detail) == 703
    for c, k in groups.items():
        for p, m in k["people"].items():
            print(c, p, m["n"], m["mean"], [(q["key"], q["n"]) for q in m["alerts"]])


if __name__ == "__main__":
    make()
