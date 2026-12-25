"""Run from the code root. These tests do not use real recordings."""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]


def invoke(path, work, command):
    env = dict(os.environ, BENCH_DATA=str(path), BENCH_WORK=str(work))
    env.pop("BENCH_INPUT", None)
    return subprocess.run(
        [sys.executable, ROOT / "bench.py", *command], cwd=path.parent,
        env=env, capture_output=True, text=True,
    )


class TestLayout(unittest.TestCase):
    def test_inputs_are_external(self):
        with TemporaryDirectory() as tmp:
            data = Path(tmp) / "data with spaces"
            work = Path(tmp) / "run"
            (data / "标注").mkdir(parents=True)
            (data / "观测").mkdir()
            names = ["alpha", "beta"]
            (data / "标注/lib.json").write_text(json.dumps({"names": names}))
            (data / "标注/文案.json").write_text("{}")
            (data / "观测/scene.json").write_text("{}")
            for label in ("视角1", "视角2"):
                folder = data / "原始视频" / label
                folder.mkdir(parents=True)
                for name in names:
                    for i in range(1, 6):
                        (folder / f"{name}{i}.mp4").write_bytes(b"fixture")
            result = invoke(data, work, ["check"])
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse(work.exists())
            (folder / "alpha2.mp4").unlink()
            failed = invoke(data, work, ["check"])
            self.assertNotEqual(failed.returncode, 0)
            self.assertIn("alpha2.mp4", failed.stderr)

    def test_protect_archive_and_sources(self):
        with TemporaryDirectory() as tmp:
            data = Path(tmp) / "test-data"
            for work in (ROOT / "cache", data, data / "原始视频", data / "观测",
                         data / "成果/交付", data / "标注", data / "网页视频"):
                failed = invoke(data, work, ["check"])
                self.assertNotEqual(failed.returncode, 0)
                self.assertIn("不可与", failed.stderr)

    def test_new_files_remain_out_of_git(self):
        if not (ROOT / ".git").exists():
            self.skipTest("Not a checkout")
        items = [
            "data/private.json", "运动.mp4", "weight.onnx", "result.glb",
            "trace.npz", "sets.csv", "snapshot.zip", "private.env", "output.mjpeg",
            "cache/steps.py", "交付/打开回放.html", "三维回放_无原片.html",
            "卧推肌群分析.html", "卧推逐次复盘.html", "卧推逐次复盘.pdf",
            "肌群分析/视频/example.mp4", "肌群分析/模型/example.glb",
            ".openai/hosting.json", "web/node_modules/example/data.js",
        ]
        run = subprocess.run(
            ["git", "check-ignore", "--no-index", "-z", "--stdin"],
            input=b"\0".join(x.encode() for x in items) + b"\0", cwd=ROOT, capture_output=True,
        )
        self.assertEqual(set(run.stdout.decode().strip("\0").split("\0")), set(items))


if __name__ == "__main__":
    unittest.main()
