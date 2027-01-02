"""Tests for skills/work-loop/scripts/command-guard.js, run with `python3 -m unittest`."""

import json
import os
import shutil
import subprocess
import sys
import unittest

# `python -m unittest tests.test_command_guard` from the repo root doesn't put this folder on the path.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from guard_case import NODE, SCRIPTS, GuardCase, RepoGuardCase


class CommandGuardCase(GuardCase):
    guard_script = "command-guard.js"
    rule = None

    def assert_all_denied(self, commands, *words, **options):
        for command in commands:
            with self.subTest(command=command):
                self.assert_denied(self.guard(command, **options), f"{self.rule}:", *words)

    def assert_all_pass(self, commands, **options):
        for command in commands:
            with self.subTest(command=command):
                self.assertIsNone(self.guard(command, **options))


@unittest.skipIf(shutil.which("node") is None, "node is not installed")
class WaitCheck(CommandGuardCase):
    rule = "wait"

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
        self.assert_all_pass(commands, tool="Monitor", script_args=["wait"])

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

    def test_unknown_check_name_fails_with_its_name(self):
        result = subprocess.run([NODE, os.path.join(SCRIPTS, self.guard_script), "wiat"], input="{}",
                                capture_output=True, encoding="utf-8", env=self.env)

        self.assertEqual(result.returncode, 1)
        self.assertIn("wiat", result.stderr)


class SignedRepoCase(CommandGuardCase, RepoGuardCase):
    """Writes commits with and without a signature header, so the tests don't need a key."""

    def setUp(self):
        super().setUp()
        self.parent = ""
        self.git("config", "user.email", "test@example.com")

    def commit(self, message="Add parser", signed=False, author="test@example.com", committer="test@example.com"):
        tree = self.git("write-tree").strip()
        signature = "gpgsig -----BEGIN SSH SIGNATURE-----\n U1NIU0lH\n -----END SSH SIGNATURE-----\n" if signed else ""
        commit = (f"tree {tree}\n{self.parent}author Test <{author}> 1700000000 +0000\n"
                  f"committer Test <{committer}> 1700000000 +0000\n{signature}\n{message}\n")
        name = self.git("hash-object", "-t", "commit", "-w", "--stdin", stdin=commit).strip()
        self.git("update-ref", "HEAD", name)
        self.parent = f"parent {name}\n"
        return name


@unittest.skipIf(shutil.which("node") is None, "node is not installed")
class GithubRebaseCheck(SignedRepoCase):
    rule = "github rebase"

    def setUp(self):
        super().setUp()
        self.env["GH_REPO"] = ""
        self.git("remote", "add", "origin", "git@github.com:owner/project.git")

    def test_gh_update_branch_rebase_is_denied_in_a_signed_repo(self):
        self.commit(signed=True)

        self.assert_all_denied(["gh pr update-branch --rebase", "gh pr update-branch 23 --rebase",
                                "gh pr update-branch --rebase=true 23"], "signatures", "--force-with-lease",
                               "in a separate command", "stages.md")

    def test_gh_merge_rebase_is_denied_in_a_signed_repo(self):
        self.commit(signed=True)

        self.assert_all_denied(["gh pr merge --rebase", "gh pr merge 23 -r", "gh pr merge -rd 23", "gh pr merge -dr",
                                "gh pr merge --auto --rebase=true", "gh pr merge -r=true",
                                "gh pr merge -b 'Add a parser' --rebase", "gh pr merge --rebase 2>&1 | cat"], "--merge")

    def test_wrapped_gh_calls_are_read(self):
        self.commit(signed=True)

        self.assert_all_denied(["gh.exe pr merge -r", "/usr/bin/gh pr merge -r", "git fetch && gh pr merge -r",
                                "GH_PAGER=cat gh pr merge -r", "env GH_PAGER=cat gh pr merge -r",
                                "(gh pr merge -r)", "if true; then gh pr merge -r; fi",
                                "gh pr merge \\\n  --rebase"])
        self.assert_all_denied(["gh pr merge -r", "& gh.exe pr merge 23 --rebase", "if ($ok) {gh pr merge -r}"],
                               tool="PowerShell")

    def test_gh_rebase_in_a_substitution_is_denied(self):
        self.commit(signed=True)

        self.assert_all_denied(["x=$(gh pr merge 5 --rebase)", "x=`gh pr merge 5 --rebase`",
                                'echo "merged: $(gh pr merge 5 --rebase --body "a b")"',
                                f"x=$(cd {self.data}; ls); gh pr merge 5 --rebase",
                                "x=$( GH_REPO=owner/other gh pr view 5); gh pr merge 5 --rebase"])
        self.assert_all_pass([f"x=$(cd {self.data}; gh pr merge 5 --rebase)",
                              "git commit -m 'Drop x=$(gh pr merge 5 --rebase)'",
                              "x=$( GH_REPO=owner/other gh pr merge 5 --rebase)"])

    def test_gh_rebase_in_a_monitor_command_is_denied(self):
        self.commit(signed=True)

        self.assert_all_denied(["gh pr merge --rebase"], tool="Monitor")

    def test_gh_calls_without_a_rebase_pass(self):
        self.commit(signed=True)

        self.assert_all_pass(["gh pr update-branch 23", "gh pr merge --merge", "gh pr merge --squash -d",
                              "gh pr merge --rebase=false --merge", "gh pr merge -r=false -m", "git rebase main",
                              "gh pr view 23", "gh pr merge", "gh pr merge --rebase --help", "gh pr merge -r -h"])

    def test_rebase_flag_that_is_text_passes(self):
        self.commit(signed=True)

        self.assert_all_pass(["gh pr merge -m -b --rebase", "gh pr merge -m --body --rebase",
                              "gh pr merge -m -t -r", "gh pr merge -m -tr", "gh pr merge -mb 'use -r'",
                              "gh pr merge -s --subject 'Drop --rebase'", "gh pr merge -s -- -r",
                              "echo 'gh pr merge --rebase'", "git commit -m 'Stop\n\ngh pr merge --rebase\n'",
                              "cat > notes.md <<'EOF'\ngh pr merge --rebase\nEOF",
                              "# never; gh pr merge --rebase\ngh pr view"])

    # The quotes in the heredoc don't end the quotes around the command substitution.
    def test_rebase_in_a_heredoc_inside_quotes_passes(self):
        self.commit(signed=True)
        text = "$(cat <<'EOF'\nStop \"gh pr merge --rebase\" and \"x; gh pr merge --rebase\"\nEOF\n)"

        self.assert_all_pass([f'git commit -m "{text}"', f'gh pr merge --squash --body "{text}"'])
        self.assert_all_denied([f'gh pr merge --body "{text}" --rebase'])

    def test_rebase_in_a_heredoc_with_an_escaped_delimiter_passes(self):
        self.commit(signed=True)

        self.assert_all_pass(["cat > notes.md <<\\EOF\ngh pr merge --rebase\nEOF"])
        self.assert_all_denied(["cat > notes.md <<\\EOF\nnotes\nEOF\ngh pr merge --rebase"])

    def test_values_of_other_flags_are_not_read_as_the_rebase_flag(self):
        self.commit(signed=True)

        self.assert_all_pass(["gh pr merge -s -F -r", "gh pr merge -s -A -r", "gh pr merge -s --body-file --rebase",
                              "gh pr merge -s --author-email --rebase", "gh pr merge -s --match-head-commit --rebase",
                              "gh pr merge --rebase --rebase=false -s", "gh pr merge -s # --rebase"])

    def test_wait_and_rebase_in_1_command_are_both_reported(self):
        self.commit(signed=True)

        self.assert_denied(self.guard("sleep 60; gh pr merge --rebase"), "wait:", "github rebase:")

    def test_argument_picks_the_check(self):
        self.commit(signed=True)
        command = "sleep 60; gh pr merge --rebase"

        for check, rule, other in [("wait", "wait:", "github rebase:"), ("rebase", "github rebase:", "wait:")]:
            with self.subTest(check=check):
                output = self.guard(command, script_args=[check])
                self.assert_denied(output, rule)
                self.assertNotIn(other, output["permissionDecisionReason"])

    def test_git_log_settings_do_not_hide_signatures(self):
        self.commit(signed=True)
        self.git("config", "log.showSignature", "true")
        self.git("config", "color.ui", "always")
        self.git("config", "user.email", "Test@Example.com")

        self.assert_all_denied(["gh pr merge --rebase"])

    def test_email_is_not_a_pattern(self):
        self.commit(signed=True)
        self.git("config", "user.email", ".*")

        self.assert_all_pass(["gh pr merge --rebase"])

    def test_repo_without_signatures_passes(self):
        self.commit("Add parser\n\ngpgsig is a header\ngpgsig")

        self.assert_all_pass(["gh pr merge --rebase", "gh pr update-branch --rebase"])

    def test_gpgsig_after_a_carriage_return_in_a_message_does_not_count(self):
        self.commit("Add parser\rgpgsig is a header")

        self.assert_all_pass(["gh pr merge --rebase"])

    def test_signing_in_the_git_config_counts(self):
        self.git("config", "commit.gpgsign", "yes")

        self.assert_all_denied(["gh pr merge --rebase"])

    def test_signatures_of_others_do_not_count(self):
        # GitHub signs the merges that a user clicks on the site, with the user as the author.
        self.commit(signed=True, committer="noreply@github.com")
        self.commit(signed=True, committer="other-test@example.com")

        self.assert_all_pass(["gh pr merge --rebase"])

    def test_only_the_newest_50_commits_count(self):
        self.commit(signed=True)
        for _ in range(49):
            self.commit()
        self.assert_all_denied(["gh pr merge --rebase"])

        self.commit()
        self.assert_all_pass(["gh pr merge --rebase"])

    def test_unreadable_repo_passes(self):
        self.assert_all_pass(["gh pr merge --rebase"])
        self.assert_all_pass(["gh pr merge --rebase"], cwd=self.data)

        self.commit(signed=True)
        self.git("config", "--unset", "user.email")
        self.assert_all_pass(["gh pr merge --rebase"])

    def test_folder_of_a_cd_is_checked(self):
        self.commit(signed=True)

        self.assert_all_denied([f"(cd {self.data} && ls); gh pr merge --rebase"])
        self.assert_all_denied([f"cd {self.repo} && gh pr merge --rebase"], cwd=self.data)
        self.assert_all_pass([f"cd {self.data} && gh pr merge --rebase", "cd $OTHER && gh pr merge --rebase"])
        self.assert_all_pass([f"(cd {self.repo} && git fetch); gh pr merge --rebase"], cwd=self.data)

    def test_other_repo_passes(self):
        self.commit(signed=True)

        self.assert_all_pass(["gh pr merge 23 -r -R owner/other", "gh pr merge 23 -rR owner/other",
                              "gh pr merge 23 -r --repo=github.com/owner/other",
                              "gh pr -R owner/other merge 23 -r", "gh pr merge 23 -r -R $REPO",
                              "gh pr merge -r https://github.com/owner/other/pull/23",
                              "GH_REPO=owner/other gh pr merge 23 -r",
                              "export GH_REPO=owner/other\ngh pr merge 23 -r"])
        self.assert_all_pass(["$env:GH_REPO = 'owner/other'; gh pr merge 23 -r"], tool="PowerShell")
        self.env["GH_REPO"] = "owner/other"
        self.assert_all_pass(["gh pr merge 23 -r"])
        self.assert_all_denied(["GH_REPO= gh pr merge 23 -r", "export GH_REPO=\ngh pr merge 23 -r"])

    def test_gh_repo_of_another_command_or_in_text_is_ignored(self):
        self.commit(signed=True)

        self.assert_all_denied(["GH_REPO=owner/other gh pr view 23; gh pr merge 23 -r",
                                "gh pr merge 23 -r -b 'GH_REPO=owner/other'",
                                "echo GH_REPO=owner/other; gh pr merge 23 -r"])
        self.assert_all_pass(["GH_REPO=owner/other; gh pr merge 23 -r",
                              "declare -x GH_REPO=owner/other; gh pr merge 23 -r",
                              "env GH_REPO=owner/other gh pr merge 23 -r"])

    def test_named_repo_that_is_a_remote_is_checked(self):
        self.commit(signed=True)
        self.git("remote", "add", "upstream", "https://github.com/Upstream/project")

        self.assert_all_denied(["gh pr merge 23 -r -R owner/project", "gh pr merge 23 -rR github.com/Owner/Project",
                                "gh pr -R owner/project merge 23 -r", "gh pr merge 23 -r --repo upstream/project",
                                "gh pr merge 23 -r --repo https://github.com/owner/project.git",
                                "gh pr merge -r https://github.com/owner/project/pull/23",
                                "GH_REPO=owner/project gh pr merge 23 -r",
                                "GH_REPO=owner/other gh pr merge 23 -r -R owner/project"])


@unittest.skipIf(shutil.which("node") is None, "node is not installed")
class LostSignatureCheck(SignedRepoCase):
    rule = "lost signature"

    def setUp(self):
        super().setUp()
        self.git("update-ref", "refs/remotes/origin/main", self.commit("Add project", signed=True))

    def test_push_of_an_unsigned_own_commit_is_denied_in_a_signed_repo(self):
        self.commit("Add lexer", signed=True)
        name = self.commit("Add parser")

        output = self.guard("git push")
        self.assert_denied(output, "lost signature:", f"`{name[:7]} Add parser`",
                           "git rebase --force-rebase -S <base>", "the branch that theirs starts from",
                           "The remote copy of a rebased branch is the wrong base", "stages.md")
        self.assertNotIn("Add lexer", output["permissionDecisionReason"])

    def test_first_3_unsigned_commits_are_listed(self):
        for number in range(1, 6):
            self.commit(f"Add part {number}")

        output = self.guard("git push")
        self.assert_denied(output, "5 of your commits", "Add part 5", "Add part 4", "Add part 3", "and 2 more")
        self.assertNotIn("Add part 2", output["permissionDecisionReason"])

    def test_push_in_a_substitution_is_denied(self):
        self.commit()

        self.assert_all_denied(["x=$(git push 2>&1)", 'echo "$(git push)"', "x=`git push`",
                                f"x=$(cd {self.data}; ls); git push"])
        self.assert_all_pass([f"x=$(cd {self.data}; git push)", "git commit -m 'Drop x=$(git push)'"])

    def test_push_in_a_monitor_command_is_denied(self):
        self.commit()

        self.assert_all_denied(["git push"], tool="Monitor")

    # Without a remote branch nothing was pushed yet, and signing again would rewrite the whole history.
    def test_push_in_a_repo_without_remote_branches_passes(self):
        self.commit()
        self.git("update-ref", "-d", "refs/remotes/origin/main")

        self.assert_all_pass(["git push", "git push -u origin main"])

    def test_signed_commits_pass(self):
        self.commit(signed=True)

        self.assert_all_pass(["git push", "git push origin main"])

    def test_commits_of_others_pass(self):
        self.commit(author="other-test@example.com")

        self.assert_all_pass(["git push"])

    def test_commits_on_a_remote_branch_pass(self):
        self.git("update-ref", "refs/remotes/fork/old", self.commit())
        self.commit(signed=True)

        self.assert_all_pass(["git push"])

    def test_repo_without_signatures_passes(self):
        self.git("update-ref", "-d", "HEAD")
        self.parent = ""
        self.commit()

        self.assert_all_pass(["git push"])

    def test_gpgsig_in_a_message_is_not_a_signature(self):
        self.commit("Add parser\n\ngpgsig is a header\ngpgsig")
        self.commit("Add lexer\rcommit 1234\rgpgsig")

        self.assert_all_denied(["git push"], "2 of your commits")

    def test_git_settings_do_not_change_the_result(self):
        self.commit()
        for name, value in [("log.showSignature", "true"), ("color.ui", "always"), ("log.decorate", "full"),
                            ("user.email", "Test@Example.com")]:
            self.git("config", name, value)

        self.assert_all_denied(["git push"], "Add parser")

    def test_pushed_branch_is_read_from_the_refspec(self):
        self.git("switch", "-q", "-c", "unsigned")
        self.commit()
        self.git("switch", "-q", "main")

        self.assert_all_denied(["git push origin unsigned", "git push origin unsigned:feature",
                                "git push origin +unsigned", "git push -u origin main unsigned",
                                "git push origin refs/heads/unsigned", "git push origin unsigned~0:feature",
                                "git push --all", "git push --branches origin"], "Add parser")
        self.assert_all_pass(["git push", "git push origin", "git push origin main", "git push origin HEAD",
                              "git push origin main:unsigned", "git push origin missing", "git push origin $BRANCH"])

        self.git("switch", "-q", "unsigned")
        self.assert_all_denied(["git push", "git push origin HEAD", "git push -fu origin HEAD:feature",
                                "git push --force-with-lease origin @"])
        self.assert_all_pass(["git push origin main"])

    def test_deletes_dry_runs_and_tags_pass(self):
        self.commit()
        self.git("tag", "v1")

        self.assert_all_pass(["git push origin :main", "git push origin --delete main", "git push -d origin main",
                              "git push --dry-run", "git push -n", "git push -fn origin main", "git push --help",
                              "git push --tags", "git push origin --tags", "git push origin v1",
                              "git push origin tag v1", "git push origin refs/tags/v1",
                              "git push origin HEAD:refs/tags/v2"])
        self.assert_all_denied(["git push --follow-tags", "git push --tags origin main", "git push origin v1 main"])

    def test_abbreviated_options_are_read(self):
        self.commit()
        self.git("branch", "signed", "origin/main")
        self.git("tag", "v1")

        self.assert_all_pass(["git push --dry", "git push --del origin main", "git push --d origin main",
                              "git push --tag", "git push --push-opt main origin signed"])
        self.git("switch", "-q", "signed")
        self.assert_all_denied(["git push --al", "git push --br origin", "git push --push-opt ci.skip origin main",
                                "git push -- origin main"])

    def test_values_of_options_are_not_read_as_the_remote_or_a_refspec(self):
        self.commit()
        self.git("branch", "signed", "origin/main")

        self.assert_all_pass([f"git push origin {option} main signed" for option in
                              ["-o", "-fo", "--push-option", "--receive-pack", "--exec", "--repo"]])
        self.assert_all_denied(["git push -o signed origin", "git push -onotify origin", "git push -o -n origin main",
                                "git push --push-option=ci.skip origin main", "git push --repo origin"])

    def test_wrapped_pushes_are_read(self):
        self.commit()

        self.assert_all_denied(["git fetch && git push", "git add . && git commit -m 'Add lexer' && git push",
                                "git push 2>&1 | cat", "git push origin 2>&1 | cat", "git push origin main > push.log",
                                "if true; then git push; fi", "git -c push.default=current push"])
        self.assert_all_denied(["git push", "if ($ok) {git push}"], tool="PowerShell")
        self.assert_all_pass(["echo git push", "git commit -m 'Stop\n\ngit push\n'", "git stash push",
                              "# git push", "cat > notes.md <<'EOF'\ngit push\nEOF"])

    def test_redirect_is_not_read_as_a_refspec(self):
        self.commit()
        self.git("branch", "signed", "origin/main")

        self.assert_all_denied(["git push 2>&1", "git push origin main 2>&1", "git push 2> push.log origin main"])
        self.assert_all_denied(["git push *> push.log", "git push origin *> push.log"], tool="PowerShell")
        self.assert_all_pass(["git push origin signed 2>&1", "git push > push.log origin signed",
                              "git push origin signed > main", "git push origin *> push.log"])

    def test_push_after_a_command_that_changes_the_branch_passes(self):
        self.commit()

        self.assert_all_pass(["git commit --amend -S --no-edit && git push", "git switch main && git push",
                              "git checkout main; git push", "git reset --hard origin/main; git push",
                              "git pull && git push", "git filter-branch -- main; git push",
                              "git update-ref HEAD origin/main && git push"])
        self.assert_all_denied(["git push && git switch main"])

    def test_folder_of_the_push_is_checked(self):
        self.commit()

        self.assert_all_denied([f"git -C {self.repo} push", f"cd {self.repo} && git push"], cwd=self.data)
        self.assert_all_pass([f"git -C {self.data} push", f"cd {self.data} && git push", "cd $OTHER && git push"])
        self.assert_all_pass([f"(cd {self.repo} && git status); git push"], cwd=self.data)

    def test_missing_email_passes(self):
        self.commit()
        self.git("config", "commit.gpgsign", "true")
        self.assert_all_denied(["git push"])

        self.git("config", "--unset", "user.email")
        self.assert_all_pass(["git push"])

    def test_argument_picks_the_check(self):
        self.commit()
        command = "sleep 60; git push"

        for check, rule, other in [("push", "lost signature:", "wait:"), ("wait", "wait:", "lost signature:")]:
            with self.subTest(check=check):
                output = self.guard(command, script_args=[check])
                self.assert_denied(output, rule)
                self.assertNotIn(other, output["permissionDecisionReason"])
        self.assertIsNone(self.guard(command, script_args=["rebase"]))


@unittest.skipIf(shutil.which("node") is None, "node is not installed")
class RebaseAndPushCheck(SignedRepoCase):
    rule = "rebase and push"

    def setUp(self):
        super().setUp()
        self.commit(signed=True)

    def test_rebase_and_push_in_1_command_is_denied_in_a_signed_repo(self):
        self.assert_all_denied(["git rebase main && git push --force-with-lease",
                                "git rebase --force-rebase -S origin/main && git push",
                                "git rebase --continue; git push origin main", "git rebase main\ngit status\ngit push",
                                "git switch main && git rebase origin/main && git push",
                                f"git -C {self.repo} rebase main && git push"],
                               "Run the push as its own command")
        self.assert_all_denied(["git rebase main; git push"], tool="PowerShell")
        self.assert_all_denied(["x=$(git rebase main && git push)", "x=$(git rebase main); git push"])

    def test_pull_with_a_rebase_and_push_in_1_command_is_denied(self):
        self.assert_all_denied([f"git pull {option} && git push" for option in
                                ["--rebase", "-r", "--rebase=true", "--rebase=merges", "--no-rebase --rebase"]])
        self.assert_all_pass([f"git pull {option} && git push" for option in
                              ["--rebase=false", "-rfalse", "--no-rebase", "--rebase --no-rebase"]])

    def test_rebase_that_does_not_rewrite_the_pushed_commits_passes(self):
        self.git("tag", "v1")

        self.assert_all_pass([f"git rebase {option}; git push" for option in
                              ["--abort", "--quit", "--show-current-patch", "--edit-todo"]])
        self.assert_all_pass([f"git rebase main && git push {args}" for args in
                              ["origin --delete old", "--dry-run", "--tags", "origin v1"]])
        self.assert_all_pass(["git push && git rebase main", f"git -C {self.data} rebase main && git push",
                              f"(cd {self.data} && git rebase main); git push", "echo 'git rebase main' && git push",
                              "git commit -m 'Add lexer\n\ngit rebase main\n' && git push", "git rebase main",
                              "cat > notes.md <<'EOF'\ngit rebase main\nEOF\ngit push"])

    def test_rebase_and_push_in_a_repo_without_signatures_passes(self):
        self.git("update-ref", "-d", "HEAD")
        self.parent = ""
        self.commit()

        self.assert_all_pass(["git rebase main && git push", "git pull --rebase && git push"])


@unittest.skipIf(shutil.which("node") is None, "node is not installed")
class SubscribeNote(CommandGuardCase):
    url = "https://github.com/owner/parser/pull/12"

    def note(self, command, stdout=url + "\n", **options):
        response = {"stdout": stdout, "stderr": "", "interrupted": False, "isImage": False}
        return self.guard(command, response=response, script_args=["subscribe"], **options)

    def assert_noted(self, commands, **options):
        for command in commands:
            with self.subTest(command=command):
                self.assert_warned(self.note(command, **options), self.url)

    def assert_quiet(self, commands, **options):
        for command in commands:
            with self.subTest(command=command):
                self.assertIsNone(self.note(command, **options))

    def test_note_to_subscribe_follows_gh_pr_create(self):
        output = self.note("gh pr create --title 'Add parser' --body ''")

        self.assert_warned(output, f"Subscribe to {self.url} now", "connect the repo", "ask the user", "stages.md")
        self.assertEqual(output["hookEventName"], "PostToolUse")
        self.assertEqual(self.slips(), [])

    def test_wrapped_gh_calls_are_read(self):
        self.assert_noted(["git push -u origin main && gh pr create --fill", "gh pr new --fill",
                           "GH_REPO=owner/parser gh pr create --fill", "gh -R owner/parser pr create --fill 2>&1 | cat",
                           "if true; then gh pr create --fill; fi", "(cd parser && gh pr create --fill)",
                           "gh pr create --title 'Add parser' --body-file - <<'EOF'\nAdds it.\nEOF",
                           "gh pr create --fill --dry-run; gh pr create --fill", "gh pr create --fill --web=false"])
        self.assert_noted(["gh.exe pr create --fill", "if ($ok) {gh pr create --fill}"], tool="PowerShell")

    def test_gh_calls_in_a_substitution_are_read(self):
        commands = ["url=$(gh pr create --fill); echo $url", "echo $(gh pr create --fill)",
                    "url=$(gh pr create --fill); echo \"PR: $url\"", "echo \"PR: $(gh pr create --title \"Add it\")\"",
                    "url=`gh pr create --fill`; echo $url", "echo $(echo $(gh pr create --fill))",
                    "export url=$( (cd parser) && gh pr create --fill)"]
        self.assert_noted(commands)
        self.assert_noted(commands, stdout=f"PR: {self.url}\n")
        self.assert_noted(["$url = gh pr create --fill; \"PR: $url\"", "\"PR: $(gh pr create --fill)\""],
                          tool="PowerShell", stdout=f"PR: {self.url}\r\n")

    def test_substitutions_that_open_nothing_are_quiet(self):
        self.assert_quiet(["echo '$(gh pr create --fill)'", "echo \"\\$(gh pr create --fill)\"",
                           "echo \"$(date) gh pr create\"", "echo \"`date` gh pr create\"",
                           "echo $(gh pr create --dry-run)",
                           "gh pr comment 12 --body \"$(cat <<'EOF'\n$(gh pr create)\nEOF\n)\""])
        self.assert_quiet(["url=$(gh pr create --fill 2>&1); echo \"$url\""],
                          stdout=f"a pull request for branch \"work\" already exists:\n{self.url}\n")

    def test_note_comes_when_a_later_part_of_the_command_fails(self):
        command = "git push -u origin work && gh pr create --fill && gh pr checks --watch"
        output = self.guard(command, error=f"Exit code 1\n{self.url}\nbuild\tfail\n", script_args=["subscribe"])

        self.assert_warned(output, f"Subscribe to {self.url} now")
        self.assertEqual(output["hookEventName"], "PostToolUseFailure")
        self.assertIsNone(self.guard(command, error="Exit code 1\nno commits\n", script_args=["subscribe"]))

    def test_gh_calls_that_open_nothing_are_quiet(self):
        self.assert_quiet(["gh pr create --dry-run", "gh pr create --fill --web", "gh pr create -fw",
                           "gh pr create --help", "gh pr create -h", "gh pr view 12 --json url --jq .url",
                           "gh issue create --title 'Add parser'"])

    def test_gh_pr_create_that_is_text_is_quiet(self):
        self.assert_quiet(["echo gh pr create", "gh issue create --title 'gh pr create' --body '\ngh pr create\n'",
                           "# gh pr create", "cat > notes.md <<'EOF'\ngh pr create\nEOF"])

    def test_values_of_other_flags_are_not_read_as_the_web_flag(self):
        self.assert_noted(["gh pr create --fill -Bwork", "gh pr create --fill -rwill", "gh pr create --fill -H -w",
                           "gh pr create --body '' --title --web", "gh pr create --fill --base --dry-run"])

    def test_output_without_a_new_pr_is_quiet(self):
        existing = f'a pull request for branch "work" into branch "main" already exists:\n{self.url}\n'
        for stdout in ["", "no commits between main and work\n", f"Follows {self.url}\n", existing,
                       existing.replace("\n", "\r\n")]:
            with self.subTest(stdout=stdout):
                self.assertIsNone(self.note("gh pr create --fill || true", stdout=stdout))
        self.assertIsNone(self.guard("gh pr create --fill", response="Exit code 1"))

    def test_every_new_pr_is_listed_once(self):
        other = self.url.replace("12", "13")
        output = self.note("gh pr create --fill; gh pr create --fill --head work",
                           stdout=f"Creating pull request\r\n{self.url}\r\n{other}\n{self.url}\n")

        self.assert_warned(output, f"Subscribe to {self.url} and {other} now")

    def test_note_does_not_come_before_the_command(self):
        self.assert_all_pass(["gh pr create --fill"])
        self.assert_all_pass(["gh pr create --fill"], script_args=["subscribe"])

    def test_other_checks_do_not_run_after_the_command(self):
        self.assertIsNone(self.guard("sleep 500", response={"stdout": ""}))
        self.assertIsNone(self.guard("sleep 500", error="Exit code 1"))


@unittest.skipIf(shutil.which("node") is None, "node is not installed")
class HookReply(CommandGuardCase):
    def reply(self, findings):
        script = f"require({json.dumps(os.path.join(SCRIPTS, 'command-hook.js'))})" \
                 f".runHook('command', () => ({json.dumps(findings)}))"
        event = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": "ls"}}
        result = subprocess.run([NODE, "-e", script], input=json.dumps(event), capture_output=True, check=True,
                                encoding="utf-8", env=self.env)
        return json.loads(result.stdout)["hookSpecificOutput"]

    def test_note_keeps_the_event_and_the_other_findings(self):
        note = {"kind": "note", "detail": "Read the notes."}
        self.assertEqual(self.reply([note]), {"hookEventName": "PreToolUse", "additionalContext": "Read the notes."})
        self.assertEqual(self.slips(), [])

        output = self.reply([note, {"kind": "hard", "rule": "wait", "detail": "it sleeps"}])
        self.assert_denied(output, "wait: it sleeps")
        self.assertEqual(output["additionalContext"], "Read the notes.")
        self.assertEqual([slip["rule"] for slip in self.slips()], ["wait"])


if __name__ == "__main__":
    unittest.main()
