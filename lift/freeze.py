"""Archive the measured numeric inputs separately from source, original videos and delivery."""

import json, os, hashlib, zipfile, sys
from pathlib import Path

W = Path(os.environ["W"])


def inputs():
    for p in sorted((W / "notes").glob("*.json")):
        yield p
    for p in sorted((W / "cache").glob("*")):
        if (
            p.suffix == ".npz"
            and (
                p.name.startswith(
                    (
                        "pose0-",
                        "pose1-",
                        "poseX-",
                        "far",
                        "line",
                        "cap",
                        "stab-",
                        "pan",
                        "extra",
                        "seams",
                        "offset",
                        "pairs",
                    )
                )
                or p.name.endswith("-index.npz")
            )
        ) or p.name in ["lengths.json", "initial_calib.json", "bundle.json", "syncVisual.json"]:
            yield p
    for p in sorted((W / "review").glob("*")):
        if p.suffix in (".csv", ".json"):
            yield p


def save():
    dest = W / "深蹲硬拉_数值复现.zip"
    files = list(inputs())
    assert len(files) > 220
    assert len([p for p in files if p.name.startswith("pose0-")]) == 30
    with zipfile.ZipFile(dest, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=5) as z:
        for f in files:
            z.write(f, f.relative_to(W).as_posix())
        z.writestr(
            "使用说明.txt",
            """仅用于本批两机位数据复算，含姓名及人工观测，勿发布。
完整解压后，将 LIFT_WORK 指向含 cache、notes 和 review 的这一层。
在代码仓库执行 python lifts.py refit 即可重新求解三维坐标与敏感性版本。
导出网页时把原运行目录的「网页视频」复制到本目录，再执行 python lifts.py export。
模型权重与逐帧视频代理只在重新从原片提取关键点时需要。视频和完整打印版另见交付目录。
""",
        )
    with zipfile.ZipFile(dest) as z:
        assert z.testzip() is None
        for f in files:
            assert z.read(f.relative_to(W).as_posix()) == f.read_bytes()
    print("numeric archive", len(files), dest.stat().st_size)


if __name__ == "__main__":
    save()
