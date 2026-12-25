"""Compare a fresh raw-video build to this session's frozen outputs, per recording."""

import argparse
from pathlib import Path
import csv
import json
import hashlib
import os
import numpy as np


def digest(file):
    with file.open("rb") as f:
        return hashlib.file_digest(f, "sha256").digest()


def maximum_delta(x, y):
    assert x.shape == y.shape and np.isfinite(x).all() and np.isfinite(y).all()
    return float(np.max(np.abs(x - y)))


def by_recording(catalog):
    return {m["i"]: m for c in catalog.values() for m in c["sets"].values()}


def verify(reference, trial, save=False):
    if not trial.resolve().is_dir() or trial.resolve() == reference.resolve():
        raise ValueError("请指定另一个包含原片重算结果的工作目录。")
    before, after = [
        by_recording(json.loads((f / "交付/分析索引.json").read_text())) for f in [reference, trial]
    ]
    assert sorted(before) == sorted(after) == list(range(1, 16))
    headers = [
        "原视频编号",
        "动作",
        "训练者",
        "个人组别",
        "次数",
        "帧数",
        "正面选帧一致",
        "侧后选帧一致",
        "分段一致",
        "首轮识别坐标最大差_px",
        "镜像识别坐标最大差_px",
        "第二模型坐标最大差_px",
        "三维关节点最大差_mm",
        "杠心最大差_mm",
        "单次分值最大差",
        "红色复核项和时点一致",
        "GLB逐字节一致",
        "逐帧表逐字节一致",
        "高清对照视频逐字节一致",
        "离线压缩视频逐字节一致",
    ]
    rows = []

    def pair(name):
        return [np.load(p / "cache" / (name + ".npz")) for p in (reference, trial)]

    for i in range(1, 16):
        m = before[i]
        m2 = after[i]
        assert m["uid"] == m2["uid"] and m["n"] == m2["n"] and len(m["reps"]) == len(m2["reps"])
        inp, out = pair(f"pairs{i:02d}")
        base, run = pair(f"final{i:02d}")
        xy = []
        for detector in ("pose0", "pose1", "poseX"):
            diffs = []
            for v in [1, 2]:
                a, b = pair(f"{detector}-{i:02d}-{v}")
                assert np.array_equal(a["ix"], b["ix"]) and np.array_equal(a["t"], b["t"])
                diffs.append(maximum_delta(a["p"][:, :, :2], b["p"][:, :, :2]))
            xy.append(max(diffs))
        matches = [
            np.array_equal(inp[c], out[c]) and np.array_equal(inp["pts"][:, j], out["pts"][:, j])
            for j, c in enumerate("ab")
        ]
        matches.append(np.array_equal(base["frames"], run["frames"]))
        assert np.array_equal(base["t"], run["t"])
        joint = 1000 * np.max(np.linalg.norm(base["X"] - run["X"], axis=-1))
        bar = 1000 * np.max(np.linalg.norm(base["s"][:, :3] - run["s"][:, :3], axis=-1))
        reps = list(zip(m["reps"], m2["reps"]))
        scores = max(abs(l["score"] - r["score"]) for l, r in reps)
        flags = all(l["events"] == r["events"] for l, r in reps)
        names = [
            "交付/模型/" + m["name"] + ".glb",
            "交付/逐帧数据/" + m["name"] + "_逐帧.csv",
            "交付/资源/" + m["uid"] + ".mp4",
            "网页视频/" + m["uid"] + ".mp4",
        ]
        identical = [digest(reference / file) == digest(trial / file) for file in names]

        def labels(xx):
            return ["是" if ok else "否" for ok in xx]

        rows.append(
            [
                i,
                "深蹲" if i > 10 else "罗马尼亚硬拉",
                m["athlete"],
                m["set"],
                len(reps),
                m["n"],
                *labels(matches),
                *[format(q, ".10g") for q in [*xy, joint, bar]],
                scores,
                *labels([flags, *identical]),
            ]
        )
        if not (all(matches) and scores == 0 and flags and all(identical)):
            print("请复核", i, rows[-1][6:], flush=True)
    if save:
        filename = reference / "交付/方法/原片复算核对.csv"
        with filename.open("w", encoding="utf-8-sig", newline="") as f:
            csv.writer(f).writerows([headers, *rows])
    print(
        "比对",
        len(rows),
        "组",
        sum(row[4] for row in rows),
        "次，最大分值差",
        max(row[14] for row in rows),
    )
    core = [
        "分析索引.json",
        "117次动作评分与建议.csv",
        "702项评分明细.csv",
        "建模与精度说明.html",
        "方法/独立抽查.csv",
        "方法/低位与起身抽查.csv",
        "方法/方案比较抽帧.csv",
        "方法/机位同步与组别.csv",
    ]
    for exercise in ["深蹲", "罗马尼亚硬拉"]:
        core.extend([exercise + "_肌群分析.html", exercise + "_逐次评分.csv"])
    for m in before.values():
        core.extend(["模型/" + m["name"] + ".glb", "逐帧数据/" + m["name"] + "_逐帧.csv"])
    mismatch = [
        name for name in core if digest(reference / "交付" / name) != digest(trial / "交付" / name)
    ]
    print(len(core) - len(mismatch), "/", len(core), "个核心文件逐字节一致")
    if mismatch:
        print("差异文件", mismatch)
    return rows, mismatch


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("trial", type=Path)
    parser.add_argument("--save", action="store_true")
    args = parser.parse_args()
    p = Path(os.environ.get("LIFT_WORK", Path(__file__).resolve().parents[2] / "数据/运行/深蹲硬拉"))
    verify(p, args.trial, args.save)
