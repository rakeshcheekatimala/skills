"""Offline acceptance tests for the command-line evidence checker and optional GIF."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent


class ReportTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="release check ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.plan = dict(scope="release", candidate="build-42", run="attempt-7",
                         required={"unit": "suite", "consumer": "command", "target": "manual"})
        self.rows = {
            "unit": dict(status="pass", fresh=True, exit_code=0, passed=3,
                         failed=0, skipped=0, retried=0),
            "consumer": dict(status="pass", fresh=True, exit_code=0),
            "target": dict(status="pass", fresh=True)
        }
        self.report = dict(scope="release", candidate="build-42", run="attempt-7", results=self.rows)
        for key in self.rows:
            self.file(key).write_text("Synthetic test observation", encoding="utf-8")

    def file(self, key):
        return self.root / f"evidence-{key}.txt"

    def expect(self, code, *args, raw=None):
        plan = self.root / "plan.json"
        report = self.root / "report.json"
        plan.write_text(json.dumps(self.plan), encoding="utf-8")
        report.write_text(raw if raw is not None else json.dumps(self.report), encoding="utf-8")
        result = subprocess.run([sys.executable, HERE / "check.py", plan, report, *args],
                                capture_output=True, text=True)
        output = result.stdout + result.stderr
        self.assertEqual(result.returncode, code, output)
        self.assertTrue(output.startswith({0: "FOCUSED" if args else "PASS",
                                         1: "FAIL", 2: "BLOCKED"}[code]), output)

    def test_release(self):
        self.expect(0)

    def test_partial_cannot_approve_release(self):
        for mode in ("quick", "pr"):
            self.plan["scope"] = self.report["scope"] = mode
            self.expect(2)
            self.expect(0, "--expected-scope", mode)

    def test_wrong_candidate_or_attempt(self):
        for key in ("candidate", "run"):
            self.report[key] = "old"
            self.expect(2)
            self.report[key] = self.plan[key]

    def test_host_only_leaves_target_blocked(self):
        del self.rows["target"]
        self.expect(2)

    def test_nonzero_and_failed_assertions_override_pass(self):
        self.rows["unit"]["failed"] = 1
        self.expect(1)
        self.rows["unit"]["failed"] = 0
        self.rows["consumer"]["exit_code"] = 7
        self.expect(1)

    def test_failure_takes_priority_over_gaps(self):
        del self.rows["target"]
        self.rows["extra"] = {"status": "fail"}
        self.expect(1)
        del self.rows["extra"]
        self.rows["unit"] = {"status": "fail"}
        self.expect(1)

    def test_unknown_status_and_unplanned_results(self):
        self.rows["extra"] = {"status": "pass"}
        self.expect(2)
        del self.rows["extra"]
        for value in ("FAIL", "error", "blocked", None):
            self.rows["target"] = {"status": value}
            self.expect(2)

    def test_invalid_counts_cached_and_empty_suites(self):
        baseline = self.rows["unit"]
        for key, value in (("passed", 0), ("passed", True), ("passed", -2), ("fresh", False),
                           ("skipped", 1), ("retried", 1), ("exit_code", False)):
            with self.subTest(key=key, value=value):
                self.rows["unit"] = {**baseline, key: value}
                self.expect(2)

    def test_missing_empty_and_unreadable_evidence(self):
        path = self.file("target")
        path.unlink()
        self.expect(2)
        for raw in (b"", b"  \r\n", b"\xff"):
            path.write_bytes(raw)
            self.expect(2)

    def test_symlink_evidence(self):
        path = self.file("unit")
        path.unlink()
        try:
            path.symlink_to(self.file("consumer"))
        except OSError:
            self.skipTest("Symlink creation unavailable")
        self.expect(2)

    def test_duplicate_keys_and_malformed_input(self):
        self.expect(2, raw=json.dumps(self.report).replace('"passed": 3', '"passed": 0,"passed": 3'))
        self.expect(2, raw="{")

    def test_pass_count_below_expected_minimum(self):
        self.plan["required"]["unit"] = {"kind": "suite", "minimum_passed": 4}
        self.expect(2)
        self.rows["unit"]["passed"] = 4
        self.expect(0)

    def test_invalid_plan(self):
        for required in ({}, {"../outside": "suite"}, {"unit": "unspecified"},
                         {"unit": {"kind": "suite", "minimum_passed": True}}):
            self.plan["required"] = required
            self.expect(2)


@unittest.skipUnless(importlib.util.find_spec("PIL"), "Pillow optional for visual tours")
class TourTest(unittest.TestCase):
    def test_tour_and_overwrite_protection(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "tour.gif"
            frames = [Path(tmp) / f"{n}.png" for n in range(3)]
            for color, path in zip(("red", "green", "blue"), frames):
                Image.new("RGB", (600, 350), color).save(path)
            cmd = [sys.executable, HERE / "tour.py", out, *frames]
            self.assertNotEqual(subprocess.run(cmd + ["--max-kib", "1"], capture_output=True).returncode, 0)
            self.assertFalse(out.exists())
            subprocess.run(cmd, capture_output=True, check=True)
            with Image.open(out) as image:
                self.assertEqual(image.n_frames, 3)
                self.assertEqual(image.info["duration"], 1250)
            original = out.read_bytes()
            self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
            self.assertEqual(out.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
