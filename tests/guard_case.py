"""The parts that the tests of the command guards share."""

import json
import os
import shutil
import subprocess
import tempfile
import unittest

SCRIPTS = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "skills", "work-loop", "scripts"))
NODE = shutil.which("node") or "node"

# Keeps the tests away from the machine's git config.
GIT_ENV = {
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_AUTHOR_NAME": "Test",
    "GIT_AUTHOR_EMAIL": "test@example.com",
    "GIT_COMMITTER_NAME": "Test",
    "GIT_COMMITTER_EMAIL": "test@example.com",
}


class GuardCase(unittest.TestCase):
    """Runs the script in `guard_script` on an event and checks its reply."""

    guard_script = None

    def setUp(self):
        self.data = tempfile.mkdtemp()
        self.env = dict(os.environ, CLAUDE_PLUGIN_DATA=self.data, LOTER_DATA="")

    def tearDown(self):
        shutil.rmtree(self.data, ignore_errors=True)

    def guard(self, command, tool="Bash", cwd=None, raw=None, script_args=(), response=None, error=None,
              **tool_input):
        event = {"hook_event_name": "PreToolUse", "cwd": cwd or self.data, "tool_name": tool,
                 "tool_input": {"command": command, **tool_input}}
        if response is not None:
            event.update(hook_event_name="PostToolUse", tool_response=response)
        if error is not None:
            event.update(hook_event_name="PostToolUseFailure", error=error)
        result = subprocess.run([NODE, os.path.join(SCRIPTS, self.guard_script), *script_args],
                                input=raw if raw is not None else json.dumps(event), capture_output=True,
                                encoding="utf-8", env=self.env)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)["hookSpecificOutput"] if result.stdout.strip() else None

    def assert_warned(self, output, *words):
        self.assertIsNotNone(output, "the command went through without a warning")
        self.assertNotIn("permissionDecision", output)
        for word in words:
            self.assertIn(word, output["additionalContext"])

    def assert_denied(self, output, *words):
        self.assertIsNotNone(output, "the command went through")
        self.assertEqual(output["permissionDecision"], "deny")
        for word in words:
            self.assertIn(word, output["permissionDecisionReason"])

    def slips(self):
        path = os.path.join(self.data, "slips.jsonl")
        if not os.path.exists(path):
            return []
        with open(path, encoding="utf-8") as file:
            return [json.loads(line) for line in file if line.strip()]


class RepoGuardCase(GuardCase):
    """Runs the guard in a new git repo."""

    def setUp(self):
        super().setUp()
        self.env.update(GIT_ENV)
        self.repo = tempfile.mkdtemp()
        self.git("init", "-q", "-b", "main")

    def tearDown(self):
        shutil.rmtree(self.repo, ignore_errors=True)
        super().tearDown()

    def git(self, *args, stdin=None):
        return subprocess.run(["git", *args], cwd=self.repo, env=self.env, input=stdin, check=True,
                              capture_output=True, encoding="utf-8").stdout

    def guard(self, command, cwd=None, **options):
        return super().guard(command, cwd=cwd or self.repo, **options)
