"""Shared layout for private inputs and disposable job output.

The command runner sets an absolute BENCH_WORK and starts each stage there.
Paths to other inputs never depend on the process working directory.
"""
from functools import lru_cache
import json
from html import escape
import os
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
DATA = Path(os.getenv("BENCH_DATA", CODE.parent / "数据")).expanduser().resolve()
INPUT = Path(os.getenv("BENCH_INPUT", DATA / "原始视频")).expanduser().resolve()
WORK = Path(os.getenv("BENCH_WORK", DATA / "运行")).expanduser().resolve()
ANNOTATIONS = DATA / "标注"
OBSERVATIONS = DATA / "观测"
DELIVERED = DATA / "成果"


@lru_cache(None)
def section(name):
    """Read local annotations from JSON without importing user code."""
    path = ANNOTATIONS / (name + ".json")
    if not path.is_file():
        raise FileNotFoundError(f"缺少数据文件 {path}，请检查 BENCH_DATA。")
    return json.loads(path.read_text(encoding="utf-8"))


def value(name, field):
    return section(name)[field]


def fill_template(path):
    """Substitute dataset-specific labels and report text in a local template."""
    text = Path(path).read_text(encoding="utf-8")
    for token, label in section("文案").items():
        text = text.replace("@@" + token + "@@", label)
    for tag, name in zip(["TRAINER_A", "TRAINER_B"], value("lib", "names")):
        text = text.replace("@@" + tag + "@@", escape(name))
    return text


def time_mask(t, intervals):
    """Combine open time intervals. Null means an unbounded end."""
    import numpy as np
    out = np.zeros_like(t, dtype=bool)
    for start, end in intervals:
        lo = float("-inf") if start is None else start
        hi = float("inf") if end is None else end
        out |= (t > lo) & (t < hi)
    return out
