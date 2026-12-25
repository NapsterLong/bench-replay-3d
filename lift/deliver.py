"""Package verified local outputs with a checksum list. Raw recordings and caches stay private."""

from base import OUT, W, load
from pathlib import Path
import hashlib
import zipfile

VERSION = "v1.2.0"
MEDIA = {".mp4", ".png", ".jpg", ".pdf", ".zip"}


def include():
    catalog = load(OUT / "分析索引.json")
    for name in [
        "打开训练复盘.html",
        "分析索引.json",
        "建模与精度说明.html",
        "十五组肌群速览.mp4",
        "117次动作评分与建议.csv",
        "702项评分明细.csv",
        "深蹲硬拉_15个动态模型.zip",
    ]:
        yield OUT / name
    for cat in catalog.values():
        for suffix in ["肌群分析.html", "逐次复盘.pdf", "逐次复盘.html", "逐次评分.csv"]:
            yield OUT / (cat["name"] + "_" + suffix)
        for m in cat["sets"].values():
            yield OUT / "资源" / (m["uid"] + ".mp4")
            yield OUT / "视频" / (m["name"] + "_肌群复盘.mp4")
            yield OUT / "模型" / (m["name"] + ".glb")
            yield OUT / "逐帧数据" / (m["name"] + "_逐帧.csv")
    for name in ["机位同步与组别", "方案比较抽帧", "独立抽查", "低位与起身抽查", "文件验收"]:
        yield OUT / "方法" / (name + ".csv")
    for name in [
        "使用说明.md",
        "方法/验收说明.md",
        "方法/总览页面.png",
        "方法/深蹲对照.png",
        "方法/硬拉手机对照.png",
        "方法/逐帧曲线.png",
        "方法/原片复算核对.csv",
    ]:
        f = OUT / name
        if f.is_file():
            yield f


def sha(stream):
    return hashlib.file_digest(stream, "sha256").hexdigest()


def hashed(path):
    with path.open("rb") as file:
        return sha(file)


def package():
    paths = sorted(include())
    assert len(set(paths)) == len(paths)
    for path in paths:
        if not path.is_file() or not path.resolve().is_relative_to(OUT.resolve()) or path.is_symlink():
            raise FileNotFoundError(path)
    manifest = OUT / (VERSION + ".sha256")
    checks = {f: hashed(f) for f in paths}
    manifest.write_text(
        "".join(k + "  " + f.relative_to(OUT).as_posix() + "\n" for f, k in checks.items())
    )
    checks[manifest] = hashed(manifest)
    bundle = W / "深蹲硬拉_完整交付.zip"
    tmp = bundle.with_suffix(".zip.part")
    prefix = Path("深蹲与罗马尼亚硬拉_15组")
    names = {f: (prefix / f.relative_to(OUT)).as_posix() for f in checks}
    try:
        with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=5) as z:
            for f, arc in names.items():
                z.write(
                    f,
                    arc,
                    compress_type=zipfile.ZIP_STORED if f.suffix in MEDIA else zipfile.ZIP_DEFLATED,
                )
        with zipfile.ZipFile(tmp) as z:
            assert sorted(z.namelist()) == sorted(names.values())
            for f, arc in names.items():
                # Reading every member through ZipExtFile also validates its CRC.
                with z.open(arc) as stream:
                    assert sha(stream) == checks[f], arc
        tmp.replace(bundle)
    finally:
        tmp.unlink(missing_ok=True)
    separate = [bundle, OUT / "深蹲硬拉_15个动态模型.zip", W / "深蹲硬拉_数值复现.zip"]
    (W / "压缩包校验.sha256").write_text(
        "".join(hashed(p) + "  " + p.relative_to(W).as_posix() + "\n" for p in separate if p.exists())
    )
    print("核对完成", len(names), "个文件", bundle.stat().st_size, "字节")


if __name__ == "__main__":
    package()
