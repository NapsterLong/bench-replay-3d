"""Inspectable training-review rubric, movement labels, perturbation envelopes."""

from metrics import *
from finalfit import config
from scipy.ndimage import maximum_filter1d
from dataclasses import dataclass, asdict
from collections import Counter

muscles = ["臀大肌", "腘绳肌群", "股四头肌", "竖脊肌"]
units = ["N·m/kg", "°", "N·m/kg", "°"]
labels = ["髋部杠重力矩", "髋屈角", "膝部杠重力矩", "躯干前倾角"]


@dataclass(frozen=True)
class Rule:
    key: str
    label: str
    unit: str
    weight: int
    good: float
    poor: float
    signal: float
    explanation: str

    def score(self, x):
        return np.clip((self.poor - np.asarray(x)) / (self.poor - self.good), 0.0, 1.0)

    def alert(self, x):
        return (np.asarray(x) - self.signal) * np.sign(self.poor - self.good) >= 0


common = [
    Rule(
        "level",
        "杠身水平",
        "°",
        12,
        0.8,
        3.0,
        1.65,
        "本次左右倾角绝对值的第 90 百分位。局部杆端不清时对照原片，不推断单侧无力。",
    ),
    Rule(
        "rom",
        "行程重复",
        "%",
        12,
        1.8,
        10.0,
        5.0,
        "本次从起始高点到低点的杠心高度差，相对同组中位数的绝对偏差。刻意改变幅度时请按训练目的解读。",
    ),
]
dead = [
    Rule(
        "hinge",
        "髋部后移",
        "%",
        20,
        62.0,
        27.0,
        48.0,
        "髋中心从起点到低点向后移动的距离除以估计大腿长。采用下限规则，不鼓励无限向后伸。",
    ),
    Rule(
        "late",
        "后段屈膝",
        "°",
        24,
        12.0,
        42.0,
        24.0,
        "杠铃下放到全程 28% 后，至最低点额外增加的双膝平均屈曲角。用于观察髋铰链过程是否逐渐变成下蹲。",
    ),
    Rule(
        "near",
        "杠腿间距",
        "cm",
        20,
        7.5,
        18.0,
        11.0,
        "杠铃进入膝高以下时，计算杠轴与同一高度小腿中心线之间的前后差，取每侧第 90 百分位的均值。含小腿厚度，不能等同皮肤间距。",
    ),
    Rule(
        "side",
        "杠铃横移",
        "cm",
        12,
        1.3,
        5.0,
        2.6,
        "以起止两个高点的平均横向位置为参照，杠心相对双踝中点的偏移绝对值第 93 百分位。",
    ),
    *common,
]
squat = [
    Rule(
        "path",
        "膝部轨迹",
        "cm",
        22,
        1.45,
        6.5,
        2.8,
        "在杠铃全程的 23% 至 89% 区间比较 25 个相同相对高度，起身时膝相对髋中线向内变化的第 90 百分位，取较大侧。不以膝盖是否超过脚尖评分。",
    ),
    Rule(
        "rise",
        "起身配合",
        "°",
        21,
        1.5,
        9.0,
        3.5,
        "上升前 39% 行程内，肩髋连线向前倾斜角相对底部的最大增加量。躯干本来就有前倾不扣分。",
    ),
    Rule(
        "stack",
        "杠路与支撑",
        "cm",
        18,
        4.0,
        13.0,
        7.0,
        "杠心与估计足中区域在前后方向的距离绝对值第 90 百分位。参考位置取踝前约 6.8 cm 在脚尖方向的投影，不是足底压力中心。",
    ),
    Rule(
        "drift",
        "髋部横移",
        "cm",
        15,
        1.3,
        5.0,
        2.8,
        "以起止两个高点为参照，髋中心相对双踝中点的横移绝对值第 92 百分位。",
    ),
    *common,
]


def rules(i):
    return dead if i <= 10 else squat


def nums(x, n=1):
    return np.round(np.asarray(x, float), n).tolist()


def val(r, key):
    return dict(
        hinge=r["hipratio"],
        late=r["kneetravel"].mean(),
        near=max(0, r["near"].mean()),
        side=r["side"],
        level=r["level"],
        rom=r["rom"],
        path=max(0, r["path"].max()),
        rise=r["trunkRise"],
        stack=r["stack"],
        drift=r["drift"],
    )[key]


def windows(q, r, N):
    a, b, c = int(r["start"]), int(r["bottom"]), int(r["end"])
    k = q.key
    f = int(
        dict(
            hinge=b,
            late=b,
            near=r["nearF"],
            side=r["sideF"],
            level=r["tiltF"],
            rom=b,
            path=r["pathF"],
            rise=r["riseF"],
            stack=r["stackF"],
            drift=r["driftF"],
        )[k]
    )
    lo, hi = max(a, f - 7), min(c - 1, f + 7)
    if k in ("hinge", "rom"):
        lo, hi = max(a, r["lo"] - 6), min(c - 1, r["hi"] + 5)
    if k == "late":
        lo, hi = max(r["drop"], b - 17), min(c - 1, b + 3)
    if k == "near":
        lo, hi = max(r["fnear"], lo), min(r["lnear"], hi)
    if k == "rise":
        lo, hi = b, min(c - 1, r["early"])
    region = {
        "hinge": [0, 1],
        "late": [1, 2],
        "near": [0, 3],
        "side": [0, 3],
        "level": [3],
        "rom": [0, 1 if N == 0 else 2],
        "path": [2],
        "rise": [0, 3],
        "stack": [0, 2],
        "drift": [0],
    }[k]
    side = [int(r["path"].argmax())] if k == "path" else [0, 1]
    return int(np.clip(f, lo, hi)), int(lo), int(hi), [(part, s) for part in region for s in side]


def mark_motion(i, m, states):
    X, S = m["X"], m["s"]
    c = channels(i, X, S)
    hip = np.clip(c["hip"], 0, 160)
    knee = np.clip(c["knee"], 0, 165)
    trunk = np.degrees(np.arctan2((X[:, :2] - X[:, 6:8])[:, :, 2], (X[:, :2] - X[:, 6:8])[:, :, 1]))
    lean = np.maximum(0.0, trunk)
    # Brightness is a joint-motion proxy. These four traces have different units.
    # Equal vertical load is only one assumption and is never used for muscle-force claims.
    signals = []
    for factor in [0.5, 0.45, 0.55]:
        share = np.array([[factor, 1 - factor]]) * 9.80665
        signals.append(np.stack([abs(c["hipLever"]) * share, hip, abs(c["kneeLever"]) * share, lean], 1))
    # Graded morphs schematically follow the estimated hip and knee configuration.
    # The two-joint posterior patch also accounts for knee flexion during descent.
    shape = np.stack(
        [1 - hip / 155, 1 - (hip - 0.50 * knee) / 150, 1 - knee / 155, 1 - lean / 95], axis=1
    )
    return np.array(signals), np.clip(shape, 0.0, 1.0)


def evaluate(i):
    m = np.load(D / f"final{i:02d}.npz")
    z = np.load(D / f"variant{i:02d}.npz")
    assert len(z["X"]) == len(config())
    limits = m["frames"]
    channels_all = [channels(i, x, s) for x, s in zip(z["X"], z["s"])]
    runs = [describe(c, limits) for c in channels_all]
    main = runs[0]
    n = len(m["t"])
    rt = rules(i)
    base = channels_all[0]
    confidence = m["precision"]
    res = m["barres"]
    # The tests cover only selected parameter and measurement choices.
    badtip = (confidence[:, 4] < 0.12) | (norm(res[:, 4:6]) > 10)
    weak = maximum_filter1d(badtip, 3)
    hipSpread = np.max(abs(np.stack([a["hip"] - base["hip"] for a in channels_all])), axis=(0, 2))
    kneeSpread = np.max(abs(np.stack([a["knee"] - base["knee"] for a in channels_all])), axis=(0, 2))
    barSpread = np.max(norm(z["s"][:, :, :3] - m["s"][None, :, :3]), 0) * 1000
    blocked = (hipSpread > 12) | (kneeSpread > 12) | (barSpread > 53)
    state = np.ones((n, 4, 2), np.uint8)
    bits = np.zeros(n, np.uint8)
    result = []
    for idx, r in enumerate(main):
        a, b, h = map(int, limits[idx])
        rows = [s[idx] for s in runs]
        readings = np.array([[val(row, q.key) for q in rt] for row in rows])
        fractions = np.stack([q.score(readings[:, j]) for j, q in enumerate(rt)], axis=1)
        weights = np.array([q.weight for q in rt])
        assert weights.sum() == 100
        totals = np.rint(fractions @ weights).astype(int)
        quality = []
        events = []
        for j, rule in enumerate(rt):
            raw = readings[:, j]
            flags = rule.alert(raw)
            f, l, u, loci = windows(rule, r, int(i >= 11))
            sign = True
            if rule.key == "path":
                sign = all(int(x["path"].argmax()) == loci[0][1] for x in rows)
            if rule.key == "drift":
                sign = all(np.sign(x["direction"]) == np.sign(r["direction"]) for x in rows)
            if rule.key in ("level", "side", "stack", "near") and np.mean(weak[l : u + 1]) > 0.4:
                sign = False
            alert = bool(np.all(flags) and sign and not blocked[f])
            near = bool(not alert and np.any(flags))
            if alert:
                for part, s in loci:
                    state[l : u + 1, part, s] = 2
                bits[l : u + 1] |= 1 << j
                events.append(dict(key=rule.key, frame=f, cells=loci))
            elif near:
                for part, s in loci:
                    box = state[l : u + 1, part, s]
                    box[box != 2] = 0
            quality.append(
                dict(
                    key=rule.key,
                    label=rule.label,
                    v=nums(raw[0], 2),
                    span=nums([min(raw), max(raw)], 2),
                    frac=nums(fractions[0, j], 5),
                    eligible=True,
                    alert=alert,
                    borderline=near,
                    f=f,
                    window=[l, u],
                )
            )
        note = []
        dt = load(D / "syncVisual.json")[str(i)]["dt"]
        if i == 2 and m["t"][a] + dt < 27.15 and m["t"][h] + dt >= 23.68:
            note.append("侧后机位发生转动，已跟踪背景校正，请复核本次杠路。")
        if i == 14:
            note.append("有人在后方靠近保护，远端杠铃片局部被挡。录像不能确认是否有外力协助。")
        if weak[a : h + 1].mean() > 0.115:
            note.append("杆端局部观测较弱，请以双机位画面为准。")
        if np.mean(blocked[a : h + 1]) > 0.04:
            note.append("局部关节或杠路估计对参数敏感，灰色区间只作定位。")
        sensitive = any(q["borderline"] for q in quality) or np.ptp(totals) > 8
        status = "局部受限" if note else "边界敏感" if sensitive else "常规"
        pair = np.load(D / f"pairs{i:02d}.npz")
        result.append(
            dict(
                num=idx + 1,
                lo=a,
                b=b,
                hi=h,
                down=nums(r["down"], 3),
                up=nums(r["up"], 3),
                lowTime=nums(r["lowTime"], 2),
                zone=[int(r["lo"]), int(r["hi"])],
                score=int(totals[0]),
                band=[min(totals), max(totals)],
                variants=totals.tolist(),
                weight=100,
                status=status,
                warn=note,
                aided=False,
                quality=quality,
                events=events,
                times=nums(pair["pts"][b], 3),
                span=nums(r["span"]),
                refspan=nums(r["ref"]),
                depth=nums(r["depth"]),
                hip=nums(r["hip"]),
                knee=nums(r["knee"]),
                hipDelta=nums(r["hipDelta"]),
                kneeDelta=nums(r["kneeDelta"]),
                travel=nums(r["kneetravel"]),
                back=nums(r["back"]),
                near=nums(r["near"]),
                path=nums(r["path"]),
                tr=nums(r["tr"]),
                tr0=nums(r["tr0"]),
                rise=nums(r["trunkRise"]),
                direction=nums(r["direction"]),
                kneeGap=nums(r["kneeGap"]),
                stack=nums(r["stack"]),
                signedBalance=nums(base["balance"][r["stackF"]]),
                level=nums(r["level"], 2),
                validTilt=round(100 * float(1 - weak[a : h + 1].mean())),
                visible=round(100 * float(1 - blocked[a : h + 1].mean())),
            )
        )
    state[blocked] = 0
    bits[blocked] = 0
    moments, shape = mark_motion(i, m, state)
    moments[:, blocked] = -1
    return (
        result,
        dict(
            state=state,
            shape=shape,
            moments=moments,
            blocked=blocked,
            badTilt=weak,
            flags=bits,
            barSpread=barSpread,
            kneeSpread=kneeSpread,
            hipSpread=hipSpread,
        ),
        base,
    )


if __name__ == "__main__":
    for i in range(1, 16):
        reps, d, c = evaluate(i)
        print(
            i,
            [r["score"] for r in reps],
            round(np.mean([r["score"] for r in reps]), 1),
            dict(Counter(e["key"] for r in reps for e in r["events"])),
            int(d["blocked"].sum()),
            round(np.median([np.ptp(r["band"]) for r in reps]), 1),
            flush=True,
        )
