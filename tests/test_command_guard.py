"""Tests for skills/work-loop/scripts/command-guard.js, run with `python3 -m unittest`."""

import json
import os
import shutil
import subprocess
import sys
import unittest

# `python -m unittest tests.test_command_guard` from the repo root doesn't put this folder on the path.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from guard_case import NODE, SCRIPTS, GuardCase


@unittest.skipIf(shutil.which("node") is None, "node is not installed")
class WaitCheck(GuardCase):
    guard_script = "command-guard.js"

    def assert_all_denied(self, commands, *words, **options):
        for command in commands:
            with self.subTest(command=command):
                self.assert_denied(self.guard(command, **options), "wait", *words)

    def assert_all_pass(self, commands, **options):
        for command in commands:
            with self.subTest(command=command):
                self.assertIsNone(self.guard(command, **options))

    def test_command_that_only_sleeps_is_denied(self):
        commands = ["sleep 5", "sleep 20; echo done", "sleep 1 && sleep 2", "date\nsleep 10\ndate", "sleep $DELAY",
                    "(sleep 5; echo done)", "{ sleep 5; }", "if true; then sleep 5; fi", "sleep 5 &",
                    "# wait for the build\nsleep 20 # seconds", "DELAY=5; sleep $DELAY",
                    "for i in 1 2; do sleep 10; done"]

        for background in [False, True]:
            self.assert_all_denied(commands, "only sleeps", "wakes the session", run_in_background=background)

    def test_sleep_next_to_a_wait_cd_or_exit_is_only_a_sleep(self):
        self.assert_all_denied(["sleep 5 & wait", "cd /tmp && sleep 3", "sleep 3; exit 0"], "only sleeps")
        self.assert_all_denied(["Set-Location C:/; Start-Sleep 3"], "only sleeps", tool="PowerShell")
        self.assert_all_pass(["cat a & sleep 3; wait", "cd /tmp && sleep 3 && cat a"])

    def test_sleep_in_a_substitution_is_read(self):
        self.assert_all_denied(["x=$(sleep 40; echo hi)", "x=`sleep 40; echo hi`", 'echo "$(sleep 40; cat "a b")"',
                                'echo "`sleep 40; cat a`"', "echo $(echo $(sleep 40))", "x=$(sleep 40 & cat a)",
                                "x=$(sleep 20); sleep 20; cat a"], "30 seconds")
        self.assert_all_denied(["x=$(until test -f out; do sleep 5; done; cat out)",
                                "while true; do x=$(sleep 5; cat out); done"], "loop")

    def test_short_or_detached_sleep_in_a_substitution_passes(self):
        self.assert_all_pass(["x=$(date); sleep 5; curl -s localhost", "x=$(sleep 5; cat a)",
                              "x=$(sleep 40; cat a) & npm test", "pid=$(sleep 40 > /dev/null & echo $!)",
                              "for name in $(sleep 5; ls); do cat $name; done",
                              "x=$(while read name; do echo $name; done); sleep 5; cat a"])

    def test_substitution_that_is_text_passes(self):
        self.assert_all_pass(["git commit -m 'Drop x=$(sleep 40)'", "git commit -m 'Drop `sleep 40`'",
                              'git commit -m "Drop \\$(sleep 40) and \\`sleep 40\\`"',
                              "echo \"$(git log --grep='$(sleep 40)')\"", "cat > a.sh <<'EOF'\nx=$(sleep 40)\nEOF",
                              "git commit -m \"$(cat <<'EOF'\nDrop $(sleep 40) and `sleep 40`\nEOF\n)\""])

    def test_sleep_next_to_work_is_not_only_a_sleep(self):
        self.assert_all_pass(["sleep 5; echo $(curl -s localhost)", 'sleep 5; echo "`cat build.log`"',
                              "sleep 5; echo ready > state", "sleep 5; x=$(date)",
                              "echo start | nc localhost 80; sleep 1"])

    def test_loop_with_a_sleep_is_denied_in_the_foreground(self):
        loops = ["until curl -s localhost; do sleep 1; done",
                 "while ! test -f build.log\ndo\n  echo waiting\n  sleep 2\ndone; cat build.log",
                 "for i in 1 2 3; do curl -s localhost && break; sleep 1; done",
                 "for ((i = 0; i < 5; i++)); do test -f out && break; sleep 1; done",
                 "while true; do if test -f out; then break; fi; sleep 60; done",
                 "while sleep 5; do cat build.log; done"]

        self.assert_all_denied(loops, "loop")
        self.assert_all_pass(loops, run_in_background=True)

    def test_background_loop_without_a_check_is_denied(self):
        self.assert_all_pass(["until [ -f out ]; do sleep 5; done", "until [[ -f out ]]; do sleep 5; done",
                              "until test -f out; do echo waiting; sleep 5; done"], run_in_background=True)
        self.assert_all_denied(["while true; do echo waiting; sleep 5; done",
                                "case $1 in a) sleep 5;; esac"], "only sleeps", run_in_background=True)

    def test_sleep_outside_the_loop_passes(self):
        self.assert_all_pass(["for name in a b; do cat $name; done; sleep 3; curl -s localhost",
                              "while read name; do echo $name; done < names\nsleep 3\ncurl -s localhost",
                              "while read name; do echo $name; done<names; sleep 3; curl -s localhost",
                              "for word in for while done; do echo $word; done; sleep 3; curl -s localhost"])

    def test_loop_end_after_another_block_end_is_read(self):
        self.assert_all_pass(["for i in 1 2; do if true; then echo; fi done; sleep 3; cat b",
                              "for i in 1 2; do { echo $i; } done; sleep 3; cat b",
                              "for i in 1 2; do (echo $i) done; sleep 3; cat b",
                              "for i in 1 2; do case $i in 1) echo;; esac done; sleep 3; cat b",
                              "x=$(cd a; for i in 1 2; do echo $i; done); sleep 3; cat b"])
        self.assert_all_denied(["while true; do for i in 1 2; do { cat $i; } done; sleep 3; done",
                                "(while true; do case $1 in a) cat a;; esac; sleep 3; done)"], "loop")

    def test_loop_keyword_that_is_data_passes(self):
        self.assert_all_pass(["arr=(for while); sleep 3; cat b", "[[ $a == (for|b) ]]; sleep 3; cat b",
                              "case $1 in for) cat a;; while) cat b;; esac; sleep 3; cat b"])

    def test_sleep_over_30_seconds_is_denied(self):
        commands = ["sleep 500; cat build.log", "sleep 31 && cat build.log", "sleep 30.5; cat build.log",
                    "sleep 1m; cat build.log", "sleep 2h; cat build.log", "sleep .5d; cat build.log",
                    "sleep 20 20s; cat build.log", "sleep infinity; cat build.log",
                    "npm start & sleep 45; curl localhost"]

        for background in [False, True]:
            self.assert_all_denied(commands, "30 seconds", run_in_background=background)

    def test_denied_background_sleep_names_the_loop_that_passes(self):
        command = "npm start & sleep 45; curl localhost"
        loop = "until <check>; do sleep 5; done"

        self.assert_denied(self.guard(command, run_in_background=True), "30 seconds", loop)
        self.assertNotIn(loop, self.guard(command)["permissionDecisionReason"])

    def test_sleeps_that_add_up_are_denied_in_the_foreground(self):
        command = "sleep 20; cat build.log; sleep 20; cat build.log"

        self.assert_denied(self.guard(command), "30 seconds")
        self.assertIsNone(self.guard(command, run_in_background=True))

    def test_long_sleep_next_to_a_background_loop_is_denied(self):
        loop = "until test -f out; do sleep 60; done"

        self.assert_denied(self.guard(f"{loop}; sleep 60; cat out", run_in_background=True), "30 seconds")

    def test_short_pause_passes(self):
        self.assert_all_pass(["sleep 3; curl -s localhost:8080", "npm start & sleep 5; curl -s localhost:8080",
                              "sleep 30; cat build.log", "sleep 10; cat a; sleep 20; cat b",
                              "sleep $DELAY; cat build.log"])

    # The shell goes on right after a `&`, so nothing waits for that sleep.
    def test_sleep_in_the_background_of_the_shell_passes(self):
        self.assert_all_pass(["sleep 300 & kill $!", "for i in 1 2; do sleep 60 & done; pkill sleep"])

    def test_sleep_in_a_detached_block_passes(self):
        self.assert_all_pass(["(sleep 60; kill $PID) & npm test", "{ sleep 60; kill $PID; } & npm test",
                              "(sleep 60; kill $PID) > /dev/null 2>&1 &\nnpm test",
                              "(sleep 60; kill $PID) &> /dev/null & npm test",
                              "while true; do curl -s localhost; sleep 1; done & npm test",
                              "(while true; do curl -s localhost; sleep 1; done) & npm test"])
        self.assert_all_denied(["(curl -s localhost & sleep 60; cat build.log)",
                                "(cat a) & sleep 60; cat b"], "30 seconds")
        self.assert_all_denied(["(sleep 5; echo done) &"], "only sleeps")

    def test_sleep_in_a_detached_list_passes(self):
        self.assert_all_pass(["sleep 60 && kill $PID & npm test", "sleep 60 || true & npm test",
                              "sleep 60 | cat & npm test", "sleep 60 &&\n  kill $PID & npm test",
                              "(sleep 60; cat a) && cat b & npm test", "if cat a; then sleep 60; fi & npm test",
                              "case $1 in a) sleep 60;; esac & npm test"])
        self.assert_all_denied(["sleep 60; cat a & npm test", "sleep 60\ncat a & npm test",
                                "cat a & sleep 60 && cat b"], "30 seconds")
        self.assert_all_pass(["Start-Sleep 60 && Get-Content a & Get-Content b"], tool="PowerShell")
        self.assert_all_denied(["Start-Sleep 60; Get-Content a & Get-Content b"], "30 seconds", tool="PowerShell")

    def test_redirect_next_to_a_sleep_is_read(self):
        self.assert_all_denied(["sleep 60 2>/dev/null; cat a", "sleep 60 2>&1; cat a", "sleep 60 &> out; cat a"],
                               "30 seconds")
        self.assert_all_denied(["sleep 5 2>&1", "sleep 5; echo done >&2"], "only sleeps")

    def test_function_with_a_waiting_loop_is_denied(self):
        self.assert_all_denied(["poll() { until test -f out; do sleep 5; done; }; poll",
                                "poll() {\n  until test -f out; do sleep 5; done\n}\npoll"], "loop")

    def test_sleep_in_a_case_branch_is_read(self):
        self.assert_all_denied(["case $1 in a) sleep 60;; *) cat b;; esac"], "30 seconds")
        self.assert_all_pass(["case $1 in a) sleep 5;; *) cat b;; esac"])

    def test_windows_line_endings_are_read(self):
        self.assert_all_denied(["sleep 60\r\ncat build.log\r\n"], "30 seconds")
        self.assert_all_pass(["for name in a b; do\r\ncat $name\r\ndone\r\nsleep 3\r\ncurl -s localhost\r\n"])

    def test_sleep_that_is_text_passes(self):
        self.assert_all_pass(["echo 'sleep 60'", 'git commit -m "Remove the loop\n\nsleep 60\n"',
                              "cat > wait.sh <<'EOF'\nwhile true; do\nsleep 60\ndone\nEOF", "cat sleep.txt",
                              "git log --grep sleep 60", "grep -rn 'while true; do sleep 60; done' .",
                              "# first; sleep 60\ncat build.log", "# don't wait\ngit commit -m 'Add a\nsleep 60\n'",
                              "python3 -c 'import time; time.sleep(60)'"])

    def test_sleep_inside_another_command_passes(self):
        self.assert_all_pass(["ssh host 'sleep 60'", "ssh host sleep 60", "bash -c 'sleep 60; cat build.log'",
                              "timeout 60 sleep 50"])

    def test_powershell_sleeps_are_read(self):
        long = ["Start-Sleep -Seconds 60", "start-sleep -s 60", "Start-Sleep 60", "sleep 60", "Start-Sleep -Seconds:60",
                "Start-Sleep -Milliseconds 60000", "Start-Sleep -m 60000", "Start-Sleep -ms 60000"]
        short = ["Start-Sleep -Seconds 5", "Start-Sleep -Milliseconds 500", "Start-Sleep -m 500", "sleep 5",
                 "Start-Sleep -Seconds $delay"]

        self.assert_all_denied([f"{sleep}; Get-Content build.log" for sleep in long], "30 seconds", tool="PowerShell")
        self.assert_all_pass([f"{sleep}; Get-Content build.log" for sleep in short], tool="PowerShell")
        self.assert_all_denied(short + ["Start-Sleep 5; Write-Host done"], "only sleeps", tool="PowerShell")

    def test_powershell_loop_with_a_sleep_is_denied_in_the_foreground(self):
        loops = ["while (!(Test-Path out)) { Start-Sleep 2 }",
                 "do {\n  Get-Content build.log\n  Start-Sleep -Seconds 2\n} until (Test-Path out)",
                 "foreach ($i in 1..5) { if (Test-Path out) { break }; Start-Sleep 2 }",
                 "for ($i = 0; $i -lt 5; $i++) { Get-Content build.log; Start-Sleep 2 }"]

        self.assert_all_denied(loops, "loop", tool="PowerShell")
        self.assert_all_pass(loops, tool="PowerShell", run_in_background=True)
        self.assert_all_pass(["foreach ($name in 'a', 'b') { Get-Content $name }; Start-Sleep 2; Get-Content c",
                              "do { Get-Content a } while ($false); if ($true) { Start-Sleep 2 }; Get-Content c"],
                             tool="PowerShell")

    def test_powershell_braces_without_spaces_are_read(self):
        loops = ["while($true){Get-Content a;Start-Sleep 2}", "while ($true) {Get-Content a; Start-Sleep 2}",
                 "do{Start-Sleep 2; Get-Content a}while($true)",
                 "while ($true) { $map = @{a=1}; Get-Content a; Start-Sleep 2 }"]

        self.assert_all_denied(loops, "loop", tool="PowerShell")
        self.assert_all_denied(["if ($a) {Start-Sleep 60}; Get-Content a"], "30 seconds", tool="PowerShell")
        self.assert_all_pass(["foreach ($name in 'a', 'b') {Get-Content $name}; Start-Sleep 2; Get-Content c",
                              'foreach ($name in $names) { Get-Content "${name}"}; Start-Sleep 2; Get-Content c'],
                             tool="PowerShell")

    def test_powershell_block_comment_is_skipped(self):
        self.assert_all_pass(["<#\nStart-Sleep 60\n#>\nGet-Content a"], tool="PowerShell")
        self.assert_all_denied(["<# wait #>\nStart-Sleep 60\nGet-Content a"], "30 seconds", tool="PowerShell")

    def test_monitor_command_passes(self):
        commands = ["until test -f out; do sleep 5; done", "sleep 60; cat out", "sleep 5"]

        self.assert_all_pass(commands, tool="Monitor")

    def test_denial_goes_to_the_slip_log(self):
        self.guard("sleep 5")

        self.assertEqual([(slip["check"], slip["rule"], slip["kind"]) for slip in self.slips()],
                         [("command", "wait", "hard")])

    def test_bad_input_is_ignored(self):
        self.assertIsNone(self.guard("", raw="not json"))
        self.assertIsNone(self.guard("", raw=json.dumps({"tool_name": "Bash"})))

    # The guard exits with 1 when a script it loads is missing, because Claude Code runs the command on that code.
    def test_missing_module_fails_with_its_error(self):
        alone = shutil.copy(os.path.join(SCRIPTS, self.guard_script), self.data)

        result = subprocess.run([NODE, alone], input="{}", capture_output=True, encoding="utf-8", env=self.env)

        self.assertEqual(result.returncode, 1)
        self.assertIn("command-hook", result.stderr)


if __name__ == "__main__":
    unittest.main()
