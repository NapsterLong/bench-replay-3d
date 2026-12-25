"""Convert synchronized fits to the viewer schema and coordinate spreadsheets."""

from cameras import pj
from quality import *
from motion import forward, camkey
from clips import crop
from ik import ident, bundlecams, barpoints
from finalfit import config
import csv


def sheetcsv(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f).writerows(rows)


def title(i):
    return "深蹲" if i >= 11 else "罗马尼亚硬拉"


def pack(i):
    data = np.load(D / f"final{i:02d}.npz")
    times = np.load(D / f"pairs{i:02d}.npz")
    t = data["t"]
    s = data["s"].copy()
    X = data["X"].copy()
    n = len(t)
    id = code(i)
    pair = times["pts"]
    assert len(pair) == n
    params = load(D / "lengths.json")
    cfg = params["sets"][str(i)]
    reps, d, obs = evaluate(i)
    idx = np.zeros(n, int)
    phase = [""] * n
    for r in reps:
        a, b, h = r["lo"], r["b"], r["hi"]
        idx[a : h + 1] = r["num"]
        for f in range(a, h + 1):
            phase[f] = "最低点" if f == b else "下放" if f < b else "起身"
        if i == 14:
            r["warn"][0] = "侧后方有人靠近保护，远端杠片局部被挡。录像不能确认是否有外力协助。"
    assert min(idx) > 0
    centers = barpoints(s, np.array([0.0, 1.1, -1.1, 0.703, -0.703]))
    pts = np.concatenate([X, centers], axis=1)
    cams = bundlecams()
    project = []
    for v in (1, 2):
        xx, yy, w, h = crop(i, v)
        coord = pj(cams[camkey(i, v)], pts)
        scr = forward(i, v, pair[:, v - 1], coord)
        project.append(np.rint((scr - [xx, yy]) * [720 / w, 960 / h]).astype(int))
    # Keep metric coordinates in an individual stance frame for comparable trajectories.
    origin = np.median(X[:, 10:12, :].mean(1), axis=0)
    origin[1] = 0.0
    X -= origin
    pts -= origin
    s[:, :3] -= origin
    name = params["people"][ident(i)]["name"] + "_" + title(i) + str(id[-1])
    slope = obs["slope"]
    head = data["head"]
    headpitch = gf(np.clip(np.arctan2(head[:, 1], head[:, 2]), -1.45, 0.32), 1.4)
    headyaw = gf(np.clip(np.arctan2(head[:, 0], np.maximum(0.40, head[:, 2])), -0.4, 0.4), 2)
    rig = dict(
        name=name,
        pose=X.round(6),
        s=s.round(6),
        heading=cfg["heading"],
        headPitch=headpitch.round(5),
        headYaw=headyaw.round(5),
        id=id,
        i=i,
        c=ident(i) == "c",
        fps=30,
        time=t[0],
        duration=(n - 1) / 30,
    )
    subjects = params["people"][ident(i)]
    meta = dict(
        id=id[1:],
        i=i,
        uid=id,
        n=n,
        name=name,
        person=ident(i),
        athlete=subjects["name"],
        bodyHeight=subjects["height"],
        reps=reps,
        range=data["frames"],
        span=nums((cfg["grip"][0] - cfg["grip"][1]) * 100),
        sync=nums(np.median(pair[:, 1] - pair[:, 0]), 4),
        dt=nums(t[0], 3),
        exercise=title(i),
        avg=nums(np.mean([r["score"] for r in reps])),
        set=int(id[-1]),
        feet=nums(np.median(norm(X[:, 10] - X[:, 11])) * 100),
        floorAngles=nums(np.degrees(cfg["heading"])),
        plate="空杆" if i <= 2 else "绿色杠铃片" if i <= 4 or i >= 11 else "绿色与黑色杠铃片",
        cts=int(np.sum(d["blocked"])),
        sup=int(np.sum(d["badTilt"])),
        scale=nums(origin, 4),
    )
    # The coordinate frame is right-handed; bar ends and skeletal IDs match the bench player.
    motion = dict(
        pts=np.rint(pts * 1000).astype(int),
        v1=project[0],
        v2=project[1],
        phase=idx,
        height=obs["height"].round(2),
        tilt=slope.round(2),
        original=pair.round(4),
        person=ident(i),
        degrees=obs["knee"].round(2),
        hip=obs["hip"].round(2),
        trunk=obs["trunk"].round(2),
        state=d["state"],
        shape=d["shape"].round(3),
        flags=d["flags"],
        blocked=d["blocked"],
        badTilt=d["badTilt"],
        moments=d["moments"].round(3),
        barSpread=d["barSpread"].round(1),
        kneeSpread=d["kneeSpread"].round(1),
        hipSpread=d["hipSpread"].round(1),
        balance=obs["balance"].round(2),
    )
    dump(D / ("rig-" + id + ".json"), rig)
    dump(D / ("motion-" + id + ".json"), motion)
    write_detail(meta, motion, pts, phase, times)
    return meta


def write_detail(meta, z, p, phase, pair):
    names = [
        "左肩",
        "右肩",
        "左肘",
        "右肘",
        "左腕",
        "右腕",
        "左髋",
        "右髋",
        "左膝",
        "右膝",
        "左踝",
        "右踝",
        "左握点",
        "右握点",
        "头中心",
        "杠心",
        "左杆端",
        "右杆端",
        "左套筒参照",
        "右套筒参照",
    ]
    header = [
        "帧序号_从0开始",
        "模型秒",
        "机位1原帧",
        "机位1原秒",
        "机位2原帧",
        "机位2原秒",
        "重复序号",
        "阶段",
        "杠心高_cm",
        "杠身左高为正_度",
        "左髋屈_度",
        "右髋屈_度",
        "左膝屈_度",
        "右膝屈_度",
        "躯干前倾_度",
        "杠心相对估计足中前为正_cm",
        "最大重算杠心变化_mm",
        "最大重算膝角变化_度",
        "最大重算髋角变化_度",
        "动作判断受限",
        "杆端局部受限",
    ]
    header += [f"{side}{x}对应提示" for x in muscles for side in ("左", "右")]
    header += [side + x + "_" + unit_ for x, unit_ in zip(labels, units) for side in ("左", "右")]
    header += ["复核提示"] + [n + "_" + k + "_m" for n in names for k in "XYZ"]
    cols = rules(meta["i"])
    rows = [header]
    for f in range(meta["n"]):
        warning = "、".join(q.label for j, q in enumerate(cols) if z["flags"][f] & (1 << j))
        signals = z["moments"][0, f].reshape(-1)
        rows.append(
            [
                f,
                round(f / 30, 4),
                pair["a"][f],
                z["original"][f][0],
                pair["b"][f],
                z["original"][f][1],
                z["phase"][f],
                phase[f],
                z["height"][f],
                z["tilt"][f],
                *z["hip"][f],
                *z["degrees"][f],
                z["trunk"][f],
                z["balance"][f],
                z["barSpread"][f],
                z["kneeSpread"][f],
                z["hipSpread"][f],
                int(z["blocked"][f]),
                int(z["badTilt"][f]),
                *(("灰·暂不判", "绿·符合", "红·复核")[int(c)] for c in z["state"][f].reshape(-1)),
                *(x if x >= 0 else "" for x in signals),
                warning,
                *p[f].reshape(-1).round(5),
            ]
        )
    assert len(rows[-1]) == len(header)
    sheetcsv(OUT / "逐帧数据" / (meta["name"] + "_逐帧.csv"), rows)


def allmeta(ids):
    mm = {}
    for i in ids:
        m = pack(i)
        mm[code(i)] = m
        print(i, m["n"], m["avg"], m["cts"], sum(bool(x["events"]) for x in m["reps"]), flush=True)
    dump(D / "lift-index.json", mm)
    return mm


if __name__ == "__main__":
    allmeta(list(map(int, sys.argv[1:])) or range(1, 16))
