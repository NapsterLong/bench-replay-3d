"""Synthetic tests for lift geometry. Does not open real video or raw annotations."""

import os
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import unittest
from unittest.mock import patch
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "lift"), str(ROOT / "src")]
os.environ.setdefault("W", str(ROOT.parent / "数据/运行/深蹲硬拉"))
os.environ.setdefault("X", str(ROOT.parent / "数据/原始视频/深蹲硬拉"))
os.environ.setdefault("C", str(ROOT))
from cameras import axes, pj, tri, ground, barpoints
from base import code
from metrics import bounds, span_low
from quality import rules, mark_motion
import clips
import rigid
from ik import angle, band
import lifts


class TestLifts(unittest.TestCase):
    def test_order(self):
        keys = [code(i) for i in range(1, 16)]
        self.assertEqual(keys[:3], ["dz1", "dc1", "dz2"])
        self.assertEqual(keys[-5:], ["sz1", "sc1", "sz2", "sc2", "sz3"])
        self.assertEqual(len(set(keys)), 15)

    def test_stereo_roundtrip(self):
        c1 = np.array([700.0, -0.04, 0.06, 0.075, 0.0, 1.2, 2.8, -0.01, 0.002])
        c2 = np.array([588.0, 2.11, 0.02, 0.0, 2.0, 0.85, -0.58, -0.02, 0.016])
        for c in [c1, c2]:
            np.testing.assert_allclose(axes(c) @ axes(c).T, np.eye(3), atol=1e-10)
        points = np.array([[-0.16, 0.0, 0.53], [0.18, 0.0, 0.51], [0.05, 1.39, 0.44], [0.13, 0.7, 0.59]])
        solutions, gaps = tri(c1, c2, pj(c1, points), pj(c2, points))
        np.testing.assert_allclose(gaps, 0, atol=1e-6)
        np.testing.assert_allclose(solutions, points, atol=1e-6)
        np.testing.assert_allclose(ground(c2, pj(c2, points[:2])), points[:2], atol=1e-6)

    def test_real_bar_length_and_sign(self):
        S = np.array([[0.0, 0.7, 1.0, 0.04, 0.19], [0.0, 0.25, 0.7, -0.02, -0.04]])
        p = barpoints(S, [1.10, -1.10])
        np.testing.assert_allclose(np.linalg.norm(p[:, 0] - p[:, 1], axis=1), 2.2)
        np.testing.assert_allclose(p.mean(1), S[:, :3])
        self.assertGreater(p[0, 0, 1], p[0, 1, 1])

    def test_angles(self):
        p = np.array([[0.0, 1.0, 0.0]])
        q = -p
        self.assertEqual(angle(p, p * 0, q)[0], 180)
        self.assertEqual(angle(p, p * 0, np.array([[1.0, 0.0, 0.0]]))[0], 90)

    def test_hold_does_not_split(self):
        t = np.arange(421) / 30.0
        s = np.zeros((len(t), 5))
        s[:, 1] = np.maximum(0.64, 1.0 + 0.45 * np.cos(t * np.pi / 1.75))
        with patch("metrics.load", return_value={"3": [0.0, 14.0, 0.0, 4]}):
            r = bounds(3, s, t)
        self.assertEqual(len(r), 4)
        self.assertTrue(np.array_equal(r[1:, 0], r[:-1, 2]))
        self.assertEqual(r[-1, -1], len(t) - 1)
        a, b = span_low(s[:, 1] * 100, *r[0][[1, 0, 2]])
        self.assertGreater(b - a, 10)

    def test_quality_thresholds(self):
        for ex in (1, 11):
            q = rules(ex)
            self.assertEqual(sum(item.weight for item in q), 100)
            for item in q:
                self.assertAlmostEqual(float(item.score(item.good)), 1.0)
                self.assertAlmostEqual(float(item.score(item.poor)), 0.0)
                self.assertTrue(item.alert(item.signal))
                self.assertFalse(item.alert(item.good))
        self.assertGreater(rules(3)[0].score(65), rules(3)[0].score(32))
        self.assertFalse(any(q.key in ("hold", "depth", "time") for q in rules(11)))

    def test_smoother_keeps_static_poses(self):
        v = np.ones((21, 3))
        h = np.tile(np.eye(3), (21, 1, 1))
        d = band(h, np.zeros_like(v), v, np.ones(1), np.ones(1))
        self.assertAlmostEqual(np.max(np.abs(d)), 0.0)

    def test_native_timeline(self):
        # Dropped/irregular presentation times must survive the 30 Hz display.
        rear = np.arange(202, dtype=float) * 1.001 / 30
        rear[66:] += 0.0025
        front = np.arange(410, dtype=float) / 60
        offset = 0.1236
        with (
            TemporaryDirectory() as tmp,
            patch.object(rigid, "D", Path(tmp)),
            patch.object(clips, "D", Path(tmp)),
            patch.object(rigid, "shift", return_value=offset),
            patch.object(clips, "shift", return_value=offset),
            patch.object(clips, "truepts", side_effect=[front, rear]),
            patch.object(rigid, "lin", return_value=rear[25:150] - offset),
        ):
            np.savez(Path(tmp) / "02-2-index.npz", t=rear)
            a, b = clips.frameids(2)
            np.testing.assert_array_equal(b, np.arange(25, 150))
            target = rear[b] - offset
            np.testing.assert_array_equal(a, abs(front[:, None] - target).argmin(0))
            with np.load(Path(tmp) / "pairs02.npz") as pairs:
                np.testing.assert_array_equal(pairs["pts"], np.column_stack((front[a], rear[b])))
                np.testing.assert_array_equal(pairs["t"], target)
                self.assertLessEqual(abs(pairs["res"]).max(), 1 / 120)

    def test_nonuniform_frame_selection(self):
        ids = np.array([4, 6, 8, 11, 13, 15, 17, 20])
        self.assertEqual(
            clips.select(ids),
            "between(n,4,8)*not(mod(n-4,2))+between(n,11,17)*not(mod(n-11,2))+between(n,20,20)",
        )
        self.assertEqual(clips.select([0, 1, 2, 3]), "between(n,0,3)")

    def test_missing_frame_rejected(self):
        with (
            TemporaryDirectory() as tmp,
            patch.object(clips, "D", Path(tmp)),
            patch.object(clips, "nativegrid", return_value=(np.arange(4) / 30, np.arange(4))),
            patch.object(clips, "shift", return_value=0),
            patch.object(
                clips, "truepts", side_effect=[np.array([0.0, 1 / 60, 1 / 30]), np.arange(4) / 30]
            ),
        ):
            with self.assertRaises(AssertionError):
                clips.frameids(2)
            self.assertFalse((Path(tmp) / "pairs02.npz").exists())

    def test_load_splits_leave_angle_traces_and_total_unchanged(self):
        pts = np.zeros((3, 15, 3))
        pts[:, :2, 1] = 1.0
        ones = np.ones((3, 2))
        traces = dict(hip=ones * 68, knee=ones * 50, hipLever=ones * 0.21, kneeLever=ones * 0.1)
        with patch("quality.channels", return_value=traces):
            values, shape = mark_motion(1, {"X": pts, "s": np.zeros((3, 5))}, None)
        self.assertEqual(values.shape, (3, 3, 4, 2))
        for j in [0, 1, 2]:
            np.testing.assert_allclose(values[j, :, 0, :].sum(-1), 9.80665 * 0.21)
            np.testing.assert_allclose(values[j, :, 2, :].sum(-1), 9.80665 * 0.10)
            np.testing.assert_array_equal(values[j, :, 1, :], 68)
            np.testing.assert_array_equal(values[j, :, 3, :], 0)
        np.testing.assert_allclose(values[1, :, 0, 0], values[2, :, 0, 1])
        self.assertTrue(np.all((shape >= 0) & (shape <= 1)))

    def test_first_camera_pass_ignores_cached_seams(self):
        with (
            patch.object(rigid, "measure", return_value={"t": [0.0]}) as observed,
            patch.object(rigid, "load", return_value=np.zeros(63)),
            patch.object(rigid, "solve", return_value=1) as solve,
        ):
            self.assertEqual(rigid.seed(11), 1)
            observed.assert_called_once_with(11, twice=False, use_marks=False)
            self.assertTrue(solve.call_args.kwargs["cams"]["seed"])
        with (
            patch.object(rigid, "measure") as observed,
            patch.object(rigid, "load", return_value=np.zeros(63)),
            patch.object(rigid, "solve", return_value=1) as solve,
        ):
            z = {"t": [0.0], "seam": [0.0]}
            rigid.seed(11, z)
            self.assertIs(solve.call_args.kwargs["z"], z)
            observed.assert_not_called()

    def test_protected_paths(self):
        for path in [lifts.ROOT, lifts.SOURCE, lifts.DATA / "成果", lifts.DATA / "运行/肌群分析"]:
            with patch.object(lifts, "WORK", path), self.assertRaises(SystemExit):
                lifts.safe()


if __name__ == "__main__":
    unittest.main()
