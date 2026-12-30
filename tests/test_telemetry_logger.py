"""Offline tests for the telemetry gap finder (no ur_rtde, URSim or robot needed)."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import telemetry_logger


def write_log(path: Path, rows: list[str]) -> None:
    path.write_text("timestamp,joint_0\n" + "\n".join(rows) + "\n", encoding="utf-8")


class FindGapsTests(unittest.TestCase):
    def test_no_gaps_in_a_steady_50hz_log(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "steady.csv"
            write_log(path, [f"{i / 50:.3f},{i}" for i in range(100)])
            self.assertEqual(telemetry_logger.find_gaps(str(path)), [])

    def test_a_long_pause_is_reported_with_its_duration(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "gap.csv"
            rows = [f"{i / 50:.3f},{i}" for i in range(10)]
            rows += [f"{0.7 + i / 50:.3f},{i}" for i in range(10)]
            write_log(path, rows)
            gaps = telemetry_logger.find_gaps(str(path))
            self.assertEqual(len(gaps), 1)
            start, end, duration = gaps[0]
            self.assertAlmostEqual(start, 0.18, places=6)
            self.assertAlmostEqual(end, 0.70, places=6)
            self.assertAlmostEqual(duration, 0.52, places=6)

    def test_threshold_multiplier_controls_what_counts_as_a_gap(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "small_gap.csv"
            # 0.10 s between samples at 50 Hz is 5x the expected interval.
            write_log(path, ["0.00,0", "0.10,1", "0.12,2"])
            self.assertEqual(len(telemetry_logger.find_gaps(str(path), threshold_multiplier=3.0)), 1)
            self.assertEqual(telemetry_logger.find_gaps(str(path), threshold_multiplier=10.0), [])

    def test_truncated_last_row_is_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "truncated.csv"
            write_log(path, ["0.00,0", "0.02,1", "0.04,2", "0.06"])
            self.assertEqual(telemetry_logger.find_gaps(str(path)), [])

    def test_missing_or_empty_file_has_no_gaps(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(telemetry_logger.find_gaps(str(Path(tmp) / "missing.csv")), [])
            empty = Path(tmp) / "empty.csv"
            empty.write_text("", encoding="utf-8")
            self.assertEqual(telemetry_logger.find_gaps(str(empty)), [])


if __name__ == "__main__":
    unittest.main()
