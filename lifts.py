#!/usr/bin/env python3
"""CLI for the paired Romanian-deadlift and squat recordings. Local output only."""

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import json

ROOT = Path(__file__).resolve().parent
DATA = Path(os.getenv("BENCH_DATA", ROOT.parent / "数据")).expanduser().resolve()
SOURCE = Path(os.getenv("LIFT_INPUT", DATA / "原始视频/深蹲硬拉")).expanduser().resolve()
WORK = Path(os.getenv("LIFT_WORK", DATA / "运行/深蹲硬拉")).expanduser().resolve()


def safe():
    if SOURCE.is_relative_to(ROOT) or DATA.is_relative_to(ROOT):
        raise SystemExit("请在代码仓库外存放原片和标注。")
    for base in [
        ROOT,
        SOURCE,
        DATA / "成果",
        DATA / "原始视频",
        DATA / "标注",
        DATA / "模型权重",
        DATA / "观测",
        DATA / "运行/肌群分析",
    ]:
        if WORK.is_relative_to(base) or base.is_relative_to(WORK):
            raise SystemExit("工作目录不能与代码、原片、原版回放或参考数据重叠。")


def check():
    files = [SOURCE / f"视角{v}" / f"{i}.mp4" for i in range(1, 16) for v in (1, 2)]
    if not all(p.is_file() and p.stat().st_size for p in files):
        raise SystemExit("请检查两个机位的 1.mp4 至 15.mp4。")
    notes = WORK / "notes"
    info = json.loads((notes / "sets.json").read_text())
    assert len(info) == 15
    n = [sum(c[3] for k, c in info.items() if (int(k) > 10) == kind) for kind in (False, True)]
    print(f"{len(files)} 条原片，硬拉 {n[0]} 次，深蹲 {n[1]} 次。")
    print("工作目录", WORK)
    print("数值观测", sum(1 for _ in (WORK / "cache").glob("*.npz")), "份")


def run(*args, **env):
    child = dict(
        os.environ,
        W=str(WORK),
        X=str(SOURCE),
        C=str(ROOT),
        BENCH_DATA=str(DATA),
        PYTHONPATH=os.pathsep.join(str(ROOT / k) for k in ("lift", "src")),
        PYTHONDONTWRITEBYTECODE="1",
        VECLIB_MAXIMUM_THREADS="1",
        OPENBLAS_NUM_THREADS="1",
        OMP_NUM_THREADS="1",
        MKL_NUM_THREADS="1",
    )
    child.update(env)
    print("运行", Path(args[1]).name, flush=True)
    subprocess.run(args, env=child, cwd=ROOT, check=True)


def stage(k, *args, **env):
    f = ROOT / "lift" / (k + ".py")
    if f.parent.resolve() != ROOT / "lift" or not f.is_file():
        raise ValueError(k)
    run(sys.executable, f, *args, **env)


def webtools():
    if not (ROOT / "web/node_modules/.bin/esbuild").is_file():
        raise SystemExit("先在代码目录执行 (cd web && npm ci --ignore-scripts)。")


def measure():
    # Preserve the original raw measurements when an alternate test directory is chosen.
    for p in ["end2end.onnx", "body7.onnx"]:
        if not (DATA / "模型权重" / p).is_file():
            raise SystemExit("缺少姿态识别权重 " + p)
    for name in ["ffmpeg", "ffprobe"]:
        if not shutil.which(name):
            raise SystemExit("缺少 " + name)
    for k in ["probe", "sync", "prepare", "references", "coarse"]:
        stage(k)
    stage("infer", FIRST="0", LAST="2")
    for k in [
        "second",
        "stabilize",
        "motion",
        "trackbar",
        "sleeve",
        "refinetrack",
        "landmarks",
        "farplate",
        "cameras",
    ]:
        stage(k)
    stage("rigid", "11", "12", "13", "14", "15")
    for k in [
        "marks",
        "marksolve",
        "bundle",
        "stats",
        "person",
        "ik",
        "validate",
        "experiment",
        "bias",
        "finalfit",
        "clips",
        "blind",
    ]:
        stage(k)


def export():
    webtools()
    stage("exporter")
    stage("coach")
    run("node", ROOT / "web/lift_model.mjs", WORK / "cache", WORK / "交付")
    stage("blind")
    stage("spotchecks")
    stage("method")
    stage("assemble")


def report():
    stage("reportframes")
    stage("reports")
    stage("assemble", "--web-only")


def movies():
    stage("movies")
    stage("webfilms")
    stage("library")


def main():
    p = argparse.ArgumentParser(description="双机位深蹲与罗马尼亚硬拉重建")
    p.add_argument(
        "action",
        choices=[
            "check",
            "measure",
            "refit",
            "export",
            "report",
            "movies",
            "verify",
            "site",
            "home",
            "freeze",
            "package",
            "all",
        ],
    )
    action = p.parse_args().action
    safe()
    if action == "check":
        check()
        return
    for f in ["cache", "review", "交付/方法", "tests"]:
        (WORK / f).mkdir(parents=True, exist_ok=True)
    if action == "measure":
        check()
        measure()
        return
    if action == "freeze":
        stage("freeze")
    if action == "package":
        stage("deliver")
    if action == "home":
        stage("library")
    if action in ("refit", "all"):
        stage("finalfit")
    if action in ("export", "all"):
        export()
    if action in ("report", "all"):
        report()
    if action in ("movies", "all"):
        movies()
    if action in ("verify", "all"):
        stage("audit")
    if action in ("site", "all"):
        webtools()
        stage("method")
        stage("assemble", "--web-only")
        stage("webfilms")
        stage("web_compact")
        stage("library")
    print("已完成本地步骤", action)


if __name__ == "__main__":
    main()
