#!/usr/bin/env python3
"""Entry point. Launch stages with a private working directory outside the repository."""
import argparse
import filecmp
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

from src.bench_config import CODE, DATA, DELIVERED, INPUT, OBSERVATIONS, WORK, fill_template, value


def check_paths():
    if DATA.is_relative_to(CODE) or INPUT.is_relative_to(CODE):
        raise SystemExit("BENCH_DATA 和 BENCH_INPUT 必须在代码仓库外。")
    for protected in (CODE, INPUT, DELIVERED, DATA / "标注", OBSERVATIONS, DATA / "网页视频", DATA / "模型权重"):
        if WORK.is_relative_to(protected) or protected.is_relative_to(WORK):
            raise SystemExit(f"运行目录 {WORK} 不可与代码、原片或留档目录重叠。")


def recordings():
    return [f"{name}{i}" for name in value("lib", "names") for i in range(1, 6)]


def check_inputs():
    files = [INPUT / f"视角{v}" / (p + ".mp4") for p in recordings() for v in (1, 2)]
    missing = [path for path in files if not path.is_file() or not path.stat().st_size]
    if missing:
        raise SystemExit(f"缺少 {len(missing)} 条原片，例如 {missing[0]}")
    if not (OBSERVATIONS / "scene.json").is_file():
        raise SystemExit(f"未找到数值观测目录 {OBSERVATIONS}")
    for p in ("web/viewer.html", "web/report.html", "site/help.html"):
        if "@@TRAINER_" in fill_template(CODE / p):
            raise SystemExit(f"未能读取 {p} 的训练者配置。")
    print(f"数据目录 {DATA}\n原片 {len(files)} 条，观测 {len(list(OBSERVATIONS.iterdir()))} 份。")


def run(*args):
    env = os.environ.copy()
    env.update(BENCH_WORK=str(WORK), BENCH_DATA=str(DATA), BENCH_INPUT=str(INPUT),
               PYTHONPATH=str(CODE / "src"), PYTHONDONTWRITEBYTECODE="1",
               NODE_PATH=str(CODE / "web/node_modules"))
    for name in ("VECLIB_MAXIMUM_THREADS", "OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS"):
        env[name] = "1"
    subprocess.run(list(args), env=env, cwd=WORK, check=True)


def step(name, *args):
    p = CODE / "src" / (name + ".py")
    if p.parent.resolve() != CODE / "src" or not p.is_file():
        raise SystemExit(f"未找到处理步骤 {name}")
    run(sys.executable, p, *args)


def prepare():
    for d in ("cache", "review", "交付/模型", "交付/方法", "交付/数据", "交付/资源", "交付/三视图"):
        (WORK / d).mkdir(exist_ok=True, parents=True)


def seed():
    files = list(OBSERVATIONS.glob("*.npz")) + list(OBSERVATIONS.glob("*.json"))
    if not files:
        raise SystemExit(f"未找到观测数据 {OBSERVATIONS}")
    for f in files:
        shutil.copyfile(f, WORK / "cache" / f.name)


def check_web():
    if not (CODE / "web/node_modules/.bin/esbuild").is_file():
        raise SystemExit("请先在代码目录运行 (cd web && npm ci)。")


def rebuild():
    check_web()
    seed()
    step("recompute")
    export_models()


def export_models():
    check_web()
    run("node", CODE / "web/model.mjs")
    run("node", CODE / "web/validate.mjs")
    (WORK / "交付/打开回放.html").write_text(fill_template(CODE / "web/viewer.html"), encoding="utf-8")
    shutil.copyfile(CODE / "web/view.css", WORK / "交付/资源/view.css")
    shutil.copyfile(CODE / "web/serve.py", WORK / "交付/本机预览.py")
    run("sh", CODE / "web/build.sh")
    step("standalone")
    step("report")


def evaluate():
    for name in ("fitbody", "grade", "experiment"):
        step(name)
    run(sys.executable, "-c", "from spotcheck import final_score; final_score()")


def attach_media():
    """Reuse the original rendered assets; never copy a result back to the reference folder."""
    reference = DELIVERED / "交付"
    files = [reference / "先读我.txt", reference / "十组动作预览.mp4",
             reference / "方法/复现资料.zip"]
    for folder in ("资源", "三视图"):
        files.extend((reference / folder).glob("*.mp4"))
    for media in files:
        dest = WORK / "交付" / media.relative_to(reference)
        if not dest.exists():
            shutil.copy2(media, dest)
    step("checklinks")
    run("node", CODE / "web/checkassets.mjs")


def site():
    check_web()
    # Transcoding is separate. Existing web clips can be reused without the original video detector.
    optimized = WORK / "网页/optimized"
    optimized.mkdir(parents=True, exist_ok=True)
    catalog = json.loads((WORK / "交付/资源/catalog.js").read_text().partition("=")[2][:-1])
    for k in catalog:
        clip = optimized / (k + ".mp4")
        if not clip.exists():
            shutil.copyfile(DATA / "网页视频" / clip.name, clip)
    preview = WORK / "交付/十组动作预览.mp4"
    if not preview.exists():
        shutil.copyfile(DELIVERED / "交付" / preview.name, preview)
    run(sys.executable, CODE / "site/assemble.py")
    run(CODE / "web/node_modules/.bin/esbuild", CODE / "site/web/app.mjs",
        "--bundle", "--minify", "--format=iife", "--target=safari16,chrome110",
        "--outfile=" + str(WORK / "网页/站点/assets/bench.js"))
    run(sys.executable, CODE / "site/portable.py")


def verify():
    expected = DELIVERED / "交付"
    files = [expected / "模型" / (p + ".glb") for p in recordings()]
    files += sorted((expected / "数据").glob("*.csv"))
    files += [expected / n for n in ("打开回放.html", "三维回放_无原片.html", "方法/解决方案.html")]
    if len(files) != 28:
        raise SystemExit("参考文件不完整，预期 10 个 GLB、15 份 CSV 和 3 个网页。")
    bad = []
    for f in files:
        result = WORK / f.relative_to(DELIVERED)
        if not f.is_file() or not result.is_file() or not filecmp.cmp(f, result, shallow=False):
            bad.append(str(result))
    if bad:
        raise SystemExit("缺失或与原交付版不一致的文件\n" + "\n".join(bad))
    print(f"已逐字节核对 {len(files)} 个文件，全部与留档相同。")


def muscles():
    check_web()
    step("muscle_build")


def muscle_report():
    step("muscle_report")


def muscle_video():
    check_web()
    step("muscle_video")


def main():
    parser = argparse.ArgumentParser(description="双机位卧推重建与本地发布工具")
    parser.add_argument("command", choices=["check", "muscles", "muscle-report", "muscle-video", "rebuild", "export", "evaluate", "verify", "media", "site", "step", "all"])
    parser.add_argument("args", nargs=argparse.REMAINDER, help="step 后为 src 中的脚本名和参数")
    a = parser.parse_args()
    check_paths()
    if a.command != "step" and a.args:
        parser.error("只有 step 接受附加参数。")
    if a.command == "check":
        check_inputs()
        return
    if a.command == "step" and not a.args:
        parser.error("请给出处理步骤，例如 step probe。")
    if a.command in ("muscles", "muscle-report", "muscle-video"):
        WORK.mkdir(exist_ok=True, parents=True)
    else:
        prepare()
    if a.command == "step":
        step(*a.args)
        return
    plan = {"muscles": [muscles], "muscle-report": [muscle_report],
            "muscle-video": [muscle_video], "export": [export_models],
            "rebuild": [rebuild], "evaluate": [evaluate], "verify": [verify],
            "media": [attach_media], "site": [site],
            "all": [rebuild, evaluate, verify, attach_media, site]}
    for fn in plan[a.command]:
        print(f"运行 {fn.__name__}，输出目录 {WORK}", flush=True)
        fn()


if __name__ == "__main__":
    main()
