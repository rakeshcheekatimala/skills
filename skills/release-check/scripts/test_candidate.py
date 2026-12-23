"""Test candidate IDs against real staged, unstaged and untracked changes."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from candidate import candidate

HERE = Path(__file__).resolve().parent


class CandidateTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.git("init", "-q")
        (self.root / ".gitignore").write_text("ignored.log\n")
        self.file = self.root / "with space.txt"
        self.file.write_text("original")
        self.git("add", ".")

    def git(self, *args):
        subprocess.run(["git", "-C", self.root, *args], check=True, capture_output=True)

    def test_records_worktree_and_index(self):
        original = candidate(self.root)
        (self.root / "ignored.log").write_text("runtime output")
        self.assertEqual(candidate(self.root), original)
        self.file.write_text("edited")
        unstaged = candidate(self.root)
        self.assertNotEqual(unstaged, original)
        self.git("add", self.file.name)
        staged = candidate(self.root)
        self.assertNotEqual(staged, unstaged)
        self.file.unlink()
        self.assertNotEqual(candidate(self.root), staged)

    def test_expect_blocks_untracked_change(self):
        original = candidate(self.root)
        cmd = [sys.executable, HERE / "candidate.py", self.root, "--expect", original]
        self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
        (self.root / "new file.txt").write_text("also ships")
        self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 2)
