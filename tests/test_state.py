"""Tests for skills/work-loop/scripts/state.sh, run with `python3 -m unittest`."""

import os
import subprocess
import tempfile
import unittest

from guard_case import GIT_ENV

SCRIPT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "skills", "work-loop", "scripts", "state.sh"))


class Upstream(unittest.TestCase):
    def test_branch_without_upstream_is_reported_as_not_pushed(self):
        with tempfile.TemporaryDirectory() as repo:
            subprocess.run(["git", "init", "-q", "-b", "topic"], cwd=repo, check=True)
            result = subprocess.run(["bash", SCRIPT], cwd=repo, capture_output=True, encoding="utf-8")
        self.assertIn("branch topic isn't pushed (no upstream)", result.stdout)


class BranchesBehindTheBase(unittest.TestCase):
    """Runs the script in a repo whose `origin` is a local bare repo with 1 commit on `main`."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.env = dict(os.environ, **GIT_ENV)
        self.repo = os.path.join(folder.name, "repo")
        remote = os.path.join(folder.name, "remote.git")
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", remote], env=self.env, check=True)
        subprocess.run(["git", "init", "-q", "-b", "main", self.repo], env=self.env, check=True)
        self.git("remote", "add", "origin", remote)
        self.commit("Add project")
        self.git("push", "-q", "-u", "origin", "main")

    def git(self, *args):
        subprocess.run(["git", *args], cwd=self.repo, env=self.env, check=True, capture_output=True)

    def commit(self, message):
        self.git("commit", "-q", "--allow-empty", "-m", message)

    def add_branch(self, name, *messages):
        self.git("switch", "-q", "-c", name, "main")
        for message in messages:
            self.commit(message)
        self.git("switch", "-q", "main")

    def move_base(self):
        self.commit("Add lexer")
        self.git("push", "-q", "origin", "main")

    def branch_lines(self):
        """Returns the lines after the base line."""
        result = subprocess.run(["bash", SCRIPT], cwd=self.repo, env=self.env, capture_output=True, encoding="utf-8")
        self.assertEqual((result.returncode, result.stderr), (3, ""))
        lines = result.stdout.splitlines()
        base = next(index for index, line in enumerate(lines) if line.startswith("base origin/main: "))
        return lines[base + 1:lines.index("", base)]

    def test_unmerged_branch_behind_the_base_is_listed(self):
        self.add_branch("feat/parser", "Add parser", "Add parser errors")
        self.move_base()

        self.assertEqual(self.branch_lines(), ["branch feat/parser: 1 behind, 2 ahead"])

    def test_merged_and_up_to_date_branches_are_not_listed(self):
        self.add_branch("merged")
        self.move_base()
        self.add_branch("up-to-date", "Add parser")

        self.assertEqual(self.branch_lines(), [])

    def test_current_branch_is_not_listed_twice(self):
        self.add_branch("current", "Add parser")
        self.add_branch("other", "Add printer")
        self.move_base()
        self.git("switch", "-q", "current")

        self.assertEqual(self.branch_lines(), ["branch other: 1 behind, 1 ahead"])

    def test_local_default_branch_that_diverged_is_listed(self):
        self.add_branch("topic")
        self.move_base()
        self.git("reset", "-q", "--hard", "HEAD~1")
        self.commit("Add parser")
        self.git("switch", "-q", "topic")

        self.assertEqual(self.branch_lines(), ["branch main: 1 behind, 1 ahead"])

    def test_branch_that_shares_its_name_with_a_tag_is_counted(self):
        self.add_branch("v1", "Add parser")
        self.git("tag", "v1", "main")
        self.move_base()

        self.assertEqual(self.branch_lines(), ["branch v1: 1 behind, 1 ahead"])


if __name__ == "__main__":
    unittest.main()
