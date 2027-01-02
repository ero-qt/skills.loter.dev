"""Tests for skills/work-loop/scripts/commit-guard.js, run with `python3 -m unittest`."""

import json
import os
import shutil
import subprocess
import sys
import unittest

# `python -m unittest tests.test_commit_guard` from the repo root doesn't put this folder on the path.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from guard_case import NODE, SCRIPTS, RepoGuardCase
from test_commit_workflows import polished, proof, run

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
LEDGER = os.path.join(SCRIPTS, "ledger.js")

CO_AUTHOR = "Co-Authored-By: Someone <someone@example.com>"
TRAILER = "Generated with [Claude Code](https://claude.com/claude-code)"
SIGN_OFF = "Signed-off-by: Someone <someone@example.com>"
DASH = "—"


@unittest.skipIf(shutil.which("node") is None, "node is not installed")
class CommitGuard(RepoGuardCase):
    guard_script = "commit-guard.js"

    def setUp(self):
        super().setUp()
        self.write("README.md", "# Demo\n")
        self.git("add", "README.md")
        self.git("commit", "-q", "-m", "Add readme")

    def write(self, name, text):
        path = os.path.join(self.repo, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as file:
            file.write(text)

    def stage(self, name, text):
        self.write(name, text)
        self.git("add", name)

    def ledger(self, stage, proof):
        subprocess.run([NODE, LEDGER, "add", stage, proof], cwd=self.repo, env=self.env, check=True,
                       capture_output=True)

    def set_knobs(self, **knobs):
        folder = os.path.join(self.repo, ".git", "work-loop")
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, "knobs.json"), "w", encoding="utf-8") as file:
            json.dump(knobs, file)

    def guard(self, command='git commit -m "Add parser"', **options):
        return super().guard(command, **options)

    # A clean commit gets no output and goes through the normal permission prompt.
    def test_clean_commit_passes(self):
        self.stage("parser.py", "def parse(text):\n    return text.split()\n")

        self.assertIsNone(self.guard())

    # Commands that don't commit are never checked.
    def test_other_commands_pass(self):
        self.set_knobs(dashes="off")
        self.stage("notes.md", f"A {DASH} B\n")

        for command in ["git status", "git log --grep commit", "echo git commit", "npm test"]:
            with self.subTest(command=command):
                self.assertIsNone(self.guard(command))

    def test_trailer_lines_are_denied_at_trailers_off(self):
        self.set_knobs(trailers="off")
        self.stage("parser.py", "x = 1\n")

        for line, name in [(CO_AUTHOR, "Co-Authored-By"), (TRAILER, "generated-with"),
                           ("\U0001F916 made by a tool", "generated-with")]:
            with self.subTest(line=line):
                output = self.guard(f'git commit -m "Add parser" -m "{line}"')
                self.assert_denied(output, "trailer", name, "`trailers off`")
                self.assertNotIn("signoff", output["permissionDecisionReason"])

    def test_trailer_lines_pass_without_trailers_off(self):
        self.stage("parser.py", "x = 1\n")

        for knobs in [{}, {"trailers": "on"}, {"signoff": "off"}]:
            self.set_knobs(**knobs)
            for line in [CO_AUTHOR, TRAILER, "\U0001F916 made by a tool"]:
                for command in [f'git commit -m "Add parser" -m "{line}"',
                                f"git commit -F - <<'EOF'\nAdd parser\n\n{line}\nEOF"]:
                    with self.subTest(knobs=knobs, command=command):
                        self.assertIsNone(self.guard(command))

    def test_trailer_in_a_heredoc_message_is_denied(self):
        self.set_knobs(trailers="off")
        self.stage("parser.py", "x = 1\n")
        command = f"git commit -F - <<'EOF'\nAdd parser\n\n{TRAILER}\nEOF"

        self.assert_denied(self.guard(command), "trailer")

    def test_trailer_in_a_heredoc_with_an_escaped_delimiter_is_denied(self):
        self.set_knobs(trailers="off")

        command = f"git commit -F - <<\\EOF\nAdd parser\n\n{TRAILER}\nEOF"
        self.assert_denied(self.guard(command), "trailer")

    def test_trailer_in_a_message_file_is_denied(self):
        self.set_knobs(trailers="off")
        self.stage("parser.py", "x = 1\n")
        message = os.path.join(self.data, "message.txt")
        with open(message, "w", encoding="utf-8") as file:
            file.write(f"Add parser\n\n{TRAILER}\n")

        self.assert_denied(self.guard(f'git commit -F "{message}"'), "trailer")

    # Only a trailer line of the message counts, not other commands or a subject that talks about trailers.
    def test_trailer_words_outside_a_trailer_line_pass(self):
        self.set_knobs(trailers="off", signoff="off")
        self.stage("parser.py", "x = 1\n")

        for command in ['git commit -m "Add parser" && gh pr create --body "Generated with [Claude Code](x)"',
                        'git commit -m "Deny a Signed-off-by: line in the guard"']:
            with self.subTest(command=command):
                self.assertIsNone(self.guard(command))

    def test_blocked_line_is_reported_once(self):
        self.set_knobs(trailers="off", signoff="off")
        self.stage("parser.py", "x = 1\n")

        for count, line in enumerate([TRAILER, SIGN_OFF], 1):
            with self.subTest(line=line):
                self.guard(f'git commit -m "Add parser" -m "{line}"')
                self.assertEqual([slip["rule"] for slip in self.slips()], ["trailer"] * count)

    # `--signoff` adds a Signed-off-by line to the message.
    def signoff_commands(self):
        return ['git commit -s -m "Add parser"', 'git commit --signoff -m "Add parser"', 'git commit -sm "Add parser"',
                f'git commit -m "Add parser" -m "{SIGN_OFF}"']

    # A repo with a DCO needs the Signed-off-by line on every commit.
    def test_signoff_passes_without_a_saved_choice(self):
        self.stage("parser.py", "x = 1\n")

        for command in self.signoff_commands():
            with self.subTest(command=command):
                self.assertIsNone(self.guard(command))

    def test_signoff_passes_at_signoff_on_and_at_trailers_off(self):
        self.stage("parser.py", "x = 1\n")

        for knobs in [{"signoff": "on"}, {"trailers": "off"}]:
            self.set_knobs(**knobs)
            for command in self.signoff_commands():
                with self.subTest(knobs=knobs, command=command):
                    self.assertIsNone(self.guard(command))

    def test_signoff_is_denied_at_signoff_off(self):
        self.set_knobs(signoff="off")
        self.stage("parser.py", "x = 1\n")

        for command in self.signoff_commands():
            with self.subTest(command=command):
                output = self.guard(f'{command} -m "{CO_AUTHOR}"')
                self.assert_denied(output, "trailer", "Signed-off-by", "`signoff off`")
                self.assertNotIn("trailers off", output["permissionDecisionReason"])

    # The guard runs before the command writes the message file, so it reads the command instead.
    def test_message_that_cannot_be_read_follows_the_knobs(self):
        self.stage("parser.py", "x = 1\n")

        for line, knob in [(CO_AUTHOR, "trailers"), (TRAILER, "trailers"), (SIGN_OFF, "signoff")]:
            command = f"cat > new.txt <<'EOF'\nAdd parser\n\n{line}\nEOF\ngit commit -F new.txt"
            other = "signoff" if knob == "trailers" else "trailers"
            for knobs in [{}, {knob: "on", other: "off"}]:
                with self.subTest(line=line, knobs=knobs):
                    self.set_knobs(**knobs)
                    self.assertIsNone(self.guard(command))
            with self.subTest(line=line, knobs="off"):
                self.set_knobs(**{knob: "off"})
                self.assert_denied(self.guard(command), "trailer", f"`{knob} off`")

    # A lone variable shows nothing of the message, so the guard reads the whole command.
    def test_message_in_a_variable_follows_the_knobs(self):
        self.stage("parser.py", "x = 1\n")

        for line, knob in [(CO_AUTHOR, "trailers"), (TRAILER, "trailers"), (SIGN_OFF, "signoff")]:
            for commit in ['git commit -m "$msg"', "git commit -m ${msg}", 'git commit -m "Add parser" -m "$msg"']:
                command = f"msg='Add parser\n\n{line}'\n{commit}"
                with self.subTest(line=line, commit=commit):
                    self.set_knobs()
                    self.assertIsNone(self.guard(command))
                    self.set_knobs(**{knob: "off"})
                    self.assert_denied(self.guard(command), "trailer", f"`{knob} off`")

    # `git commit --trailer` takes `key: value` and `key=value` and writes both as a line of the message.
    def test_trailer_flag_follows_the_knobs(self):
        self.stage("parser.py", "x = 1\n")

        for flag, knob in [(f'--trailer "{CO_AUTHOR}"', "trailers"), (f'--trailer="{SIGN_OFF}"', "signoff"),
                           ('--trailer "Co-authored-by=Someone <someone@example.com>"', "trailers"),
                           ('--trailer "Signed-off-by=Someone <someone@example.com>"', "signoff")]:
            command = f'git commit -m "Add parser" {flag}'
            other = "signoff" if knob == "trailers" else "trailers"
            with self.subTest(flag=flag):
                self.set_knobs(**{other: "off"})
                self.assertIsNone(self.guard(command))
                self.set_knobs(**{knob: "off"})
                self.assert_denied(self.guard(command), "trailer", f"`{knob} off`")

        self.set_knobs(trailers="off", signoff="off")
        self.assertIsNone(self.guard('git commit -m "Add parser" --trailer "Fixes: 12"'))

    # Bash turns the `\n` of `$'...'` and `printf` into a line break.
    def test_trailer_after_an_escaped_line_break_is_denied(self):
        self.set_knobs(trailers="off", signoff="off")
        self.stage("parser.py", "x = 1\n")

        for line, knob in [(CO_AUTHOR, "trailers"), (SIGN_OFF, "signoff")]:
            for command in [f"git commit -m $'Add parser\\n\\n{line}'",
                            f"msg=$'Add parser\\n\\n{line}'; git commit -m \"$msg\"",
                            f"printf 'Add parser\\n\\n{line}\\n' > new.txt && git commit -F new.txt"]:
                with self.subTest(command=command):
                    self.assert_denied(self.guard(command), "trailer", f"`{knob} off`")

    def test_every_blocked_line_is_listed_with_its_knob(self):
        self.set_knobs(trailers="off", signoff="off")
        self.stage("parser.py", "x = 1\n")

        output = self.guard(f'git commit -s -m "Add parser\r\n\r\n{CO_AUTHOR}\r\n{SIGN_OFF}\r\n{TRAILER}"')

        self.assert_denied(output, "Co-Authored-By", "generated-with", "Signed-off-by")
        reason = output["permissionDecisionReason"]
        self.assertEqual((reason.count("`trailers off`"), reason.count("`signoff off`")), (2, 1))
        self.assertEqual([slip["rule"] for slip in self.slips()], ["trailer"] * 3)

    # Other findings still count when a sign-off passes.
    def test_dash_next_to_a_signoff_is_denied(self):
        self.set_knobs(dashes="off")
        self.stage("parser.py", "x = 1\n")

        output = self.guard(f'git commit -s -m "Add parser {DASH} now" -m "{SIGN_OFF}"')

        self.assert_denied(output, "prose check")
        self.assertNotIn("Signed-off-by", output["permissionDecisionReason"])

    def test_repo_signoff_wins_over_the_user_signoff(self):
        with open(os.path.join(self.data, "knobs.json"), "w", encoding="utf-8") as file:
            json.dump({"signoff": "off", "trailers": "off"}, file)
        self.set_knobs(signoff="on")
        self.stage("parser.py", "x = 1\n")

        for command in self.signoff_commands():
            with self.subTest(command=command):
                self.assertIsNone(self.guard(command))
        self.assert_denied(self.guard(f'git commit -m "Add parser" -m "{CO_AUTHOR}"'), "`trailers off`")

    # A hard finding of the prose check in the staged lines denies the commit.
    def test_hard_prose_finding_in_staged_lines_is_denied(self):
        self.set_knobs(dashes="off")
        self.stage("notes.md", f"The parser stops {DASH} it reads 1 line.\n")

        self.assert_denied(self.guard(), "prose check", "notes.md")

    # Text that belongs to someone else, like a license or a house style with dashes, can stay with a ledger reason.
    def test_ledger_reason_keeps_staged_prose(self):
        self.set_knobs(dashes="off")
        self.stage("LICENSE.txt", "Copyright 2019–2024 “The Authors”\n")

        self.assert_denied(self.guard(), "prose check", 'add prose "keep:')
        self.ledger("prose", "keep: license text")
        output = self.guard()

        self.assertIsNotNone(output)
        self.assertNotIn("permissionDecision", output)
        self.assertIn("LICENSE.txt", output["additionalContext"])
        self.assertIn(("prose check", "soft"), [(slip["rule"], slip["kind"]) for slip in self.slips()])

    # The reason keeps text in staged files only. The commit message is always new text.
    def test_ledger_reason_doesnt_keep_the_message(self):
        self.set_knobs(dashes="off")
        self.stage("parser.py", "x = 1\n")
        self.ledger("prose", "keep: license text")

        self.assert_denied(self.guard(f'git commit -m "Add parser {DASH} now"'), "message")

    # A check finding only needs a look, so it doesn't deny.
    def test_check_prose_finding_passes(self):
        self.stage("notes.md", "Note that the parser reads 1 line.\n")

        self.assertIsNone(self.guard())

    def test_dash_in_the_subject_is_denied_at_dashes_off(self):
        self.stage("parser.py", "x = 1\n")
        command = f'git commit -m "Add parser {DASH} with tests"'

        self.assertIsNone(self.guard(command))
        self.set_knobs(dashes="off")
        self.assert_denied(self.guard(command), "prose check", "message", "`dashes off`")

    # The prose check that the guard starts reads the user's file from the plugin data folder.
    def test_dash_is_denied_at_dashes_off_in_the_user_file(self):
        with open(os.path.join(self.data, "knobs.json"), "w", encoding="utf-8") as file:
            json.dump({"dashes": "off"}, file)
        self.stage("notes.md", f"The parser stops {DASH} it reads 1 line.\n")

        self.assert_denied(self.guard(), "prose check", "notes.md")

    def test_prose_check_reads_the_same_user_file_without_a_plugin_data_folder(self):
        folder = os.path.join(self.data, ".claude")
        os.makedirs(folder)
        with open(os.path.join(folder, "knobs.json"), "w", encoding="utf-8") as file:
            json.dump({"dashes": "off"}, file)
        del self.env["CLAUDE_PLUGIN_DATA"]
        # `os.homedir()` reads HOME, or USERPROFILE on Windows
        self.env.update(HOME=self.data, USERPROFILE=self.data)
        self.stage("notes.md", f"The parser stops {DASH} it reads 1 line.\n")

        self.assert_denied(self.guard(), "prose check", "notes.md", "`dashes off`")

    # The guard only leaves out the trailer rules for the message, so staged files and other rules still count.
    def test_blocked_line_in_a_staged_file_is_denied(self):
        self.stage("notes.md", f"{SIGN_OFF}\n")

        self.assertIsNone(self.guard())
        self.set_knobs(signoff="off")
        self.assert_denied(self.guard(), "notes.md:1: hard: sign-off", "`signoff off`")

    def test_dash_inside_a_blocked_trailer_line_is_reported_too(self):
        self.set_knobs(trailers="off", dashes="off")
        self.stage("parser.py", "x = 1\n")

        output = self.guard(f'git commit -m "Add parser" -m "Co-Authored-By: A {DASH} B <a@example.com>"')

        self.assert_denied(output, "`trailers off`", "`dashes off`")
        self.assertEqual([slip["rule"] for slip in self.slips()], ["trailer", "prose check"])

    def test_british_spelling_never_stops_a_commit(self):
        self.set_knobs(spelling="american")
        self.stage("notes.md", "The parser initialises the colour table.\n")

        self.assertIsNone(self.guard('git commit -m "Initialise the colour table"'))

    def test_run_time_verb_in_the_subject_only_warns(self):
        self.stage("parser.py", "x = 1\n")
        finding = "message:1: warn: subject with a run-time verb: make the parser fail (`runtime-subjects off`)"
        commands = ['git commit -m "make the parser fail"',
                    "git commit -F - <<'EOF'\nmake the parser fail\nEOF",
                    "git commit -m \"$(cat <<'EOF'\nmake the parser fail\nEOF\n)\"",
                    "git commit -m $'make the parser fail\\n\\nbody'"]

        for knobs in [{}, {"runtime-subjects": "on"}]:
            self.set_knobs(**knobs)
            with self.subTest(knobs=knobs):
                self.assertIsNone(self.guard(commands[0]))

        self.set_knobs(**{"runtime-subjects": "off"})
        for command in commands:
            with self.subTest(command=command):
                self.assert_warned(self.guard(command), finding)
                slip = self.slips()[-1]
                self.assertEqual((slip["rule"], slip["kind"], slip["detail"]), ("prose check", "soft", finding))

    def test_run_time_verb_after_a_heredoc_opener_warns(self):
        self.set_knobs(**{"runtime-subjects": "off"})
        self.stage("parser.py", "x = 1\n")

        for opener in ["$(cat <<'EOF' ", "$(cat <<'EOF'\r", "$(cat<<EOF", "$( cat <<EOF", "$(cat <<-EOF"]:
            with self.subTest(opener=opener):
                self.assert_warned(self.guard(f'git commit -m "{opener}\nmake the parser fail\nEOF\n)"'),
                                   "subject with a run-time verb")

    def test_fixup_of_a_run_time_subject_passes(self):
        self.set_knobs(**{"runtime-subjects": "off"})
        self.stage("parser.py", "x = 1\n")

        self.assertIsNone(self.guard('git commit -m "fixup! make the parser fail"'))

    def test_escaped_characters_of_a_bash_message_are_read(self):
        self.set_knobs(**{"runtime-subjects": "off", "trailers": "off", "signoff": "off"})
        self.stage("parser.py", "x = 1\n")

        self.assert_warned(self.guard(r"git commit -m $'don\'t stop\n\nbody'"), "message:1: warn: ", ": don't stop (")
        for command in [r"git commit -m $'add parser\n\nmake it fail'", r"git commit -m $'add C:\\new \d'",
                        r"git commit -m 'add $' -m 'make it'", 'git commit -m "$msg"']:
            with self.subTest(command=command):
                self.assertIsNone(self.guard(command))

    def test_run_time_verb_warns_without_vale(self):
        self.env["VALE"] = os.path.join(self.data, "missing")
        self.set_knobs(**{"runtime-subjects": "off"})
        self.stage("parser.py", "x = 1\n")

        self.assert_warned(self.guard('git commit -m "make the parser fail"'), "subject with a run-time verb")

    def test_other_check_findings_of_the_message_stay_out(self):
        self.set_knobs(**{"runtime-subjects": "off"})
        self.stage("parser.py", "x = 1\n")

        output = self.guard('git commit -m "make the parser simply fail"')

        self.assert_warned(output, "subject with a run-time verb")
        self.assertNotIn("filler word", output["additionalContext"])

    def test_run_time_verb_after_blank_lines_warns(self):
        self.set_knobs(**{"runtime-subjects": "off"})
        self.stage("parser.py", "x = 1\n")

        output = self.guard("git commit -F - <<'EOF'\n\nmake the parser fail\nEOF")

        self.assert_warned(output, "message:2: warn: subject with a run-time verb")

    def test_run_time_verb_in_the_body_passes(self):
        self.set_knobs(**{"runtime-subjects": "off"})
        self.stage("parser.py", "x = 1\n")

        self.assertIsNone(self.guard('git commit -m "add parser" -m "make the parser fail"'))

    def test_run_time_verb_in_a_powershell_message_warns(self):
        self.set_knobs(**{"runtime-subjects": "off"})
        self.stage("parser.py", "x = 1\n")

        for command in ('git commit -m "make the parser fail`n`nbody"', "git commit -m @'\nmake the parser fail\n'@"):
            with self.subTest(command=command):
                self.assert_warned(self.guard(command, tool="PowerShell"), "subject with a run-time verb")

    # The text at the end of a check finding can look like a hard finding.
    def test_check_finding_that_quotes_a_hard_finding_stays_out(self):
        self.stage("parser.py", "# simply prints a.md:3: hard: trailer\n")

        for message in ("simply print a.md:3: hard: trailer", "add parser\n\nIt simply prints a.md:3: hard: trailer",
                        "add parser\n\nIt simply prints <text>:1: warn: subject"):
            with self.subTest(message=message):
                self.assertIsNone(self.guard(f'git commit -m "{message}"'))

    def test_warning_that_quotes_a_hard_finding_only_warns(self):
        self.set_knobs(**{"runtime-subjects": "off"})
        self.stage("parser.py", "x = 1\n")

        self.assert_warned(self.guard('git commit -m "make a.md:3: hard: trailer"'), "message:1: warn: ")

    def test_hard_finding_next_to_a_run_time_verb_still_denies(self):
        self.set_knobs(**{"runtime-subjects": "off", "dashes": "off"})
        self.stage("parser.py", "x = 1\n")

        self.assert_denied(self.guard(f'git commit -m "make the parser fail {DASH} once"'), "`dashes off`",
                           "`runtime-subjects off`")
        self.assertEqual([slip["kind"] for slip in self.slips()], ["hard", "soft"])

    # Short flags can come together, like `-qm` or `-vm`.
    def test_dash_in_a_message_after_joined_flags_is_denied(self):
        self.set_knobs(dashes="off")
        self.stage("parser.py", "x = 1\n")

        self.assert_denied(self.guard(f'git commit -qm "Add parser {DASH} with tests"'), "prose check", "message")

    # The guard reads the index before the command runs, so it can't see what the same command stages.
    def test_staging_in_the_commit_command_is_denied(self):
        self.write("notes.md", f"A {DASH} B\n")

        for command in ['git add -A && git commit -m "Add notes"', 'git add .\ngit commit -m "Add notes"',
                        'git rm -q old.py; git commit -m "Remove old"', 'git stage notes.md && git commit -m "Add"',
                        'git mv a.py b.py && git commit -m "Rename"']:
            with self.subTest(command=command):
                self.assert_denied(self.guard(command), "Stage by path first")

    def test_commit_flags_that_stage_are_denied(self):
        self.stage("parser.py", "x = 1\n")

        for command in ['git commit -a -m "Add parser"', 'git commit --all -m "Add parser"',
                        'git commit -qam "Add parser"', 'git commit -i parser.py -m "Add parser"',
                        'git commit --only -m "Add parser" parser.py', 'git commit -m "Add parser" README.md',
                        'git commit -m "Add parser" -- README.md']:
            with self.subTest(command=command):
                self.assert_denied(self.guard(command), "Stage by path first")

    # Flags that take a value, like --author or -C, aren't mistaken for a path.
    def test_commit_flag_values_are_not_paths(self):
        self.stage("parser.py", "x = 1\n")

        for command in ['git commit --author "Test <test@example.com>" -m "Add parser"',
                        'git commit -C HEAD --reset-author', 'git commit --amend --no-edit',
                        'git commit --cleanup strip -m "Add parser"', 'git add parser.py']:
            with self.subTest(command=command):
                self.assertIsNone(self.guard(command))

    def test_redirect_after_the_commit_is_not_a_path(self):
        self.stage("parser.py", "x = 1\n")

        for redirect in ["2>&1", "> log", ">log", "2> err.log", "&> log", ">> log", "2>/dev/null", "2>&1 | tail -3",
                         "2>&1 && git push", "> log 2>&1", "-- 2>&1"]:
            with self.subTest(redirect=redirect):
                self.assertIsNone(self.guard(f'git commit -m "Add parser" {redirect}'))
        for command in ["git commit -F - < msg.txt", 'git commit > log -m "Add parser"']:
            with self.subTest(command=command):
                self.assertIsNone(self.guard(command))
        for redirect in ["*> log", "*>log", "2>$null", "2>&1"]:
            with self.subTest(redirect=redirect, tool="PowerShell"):
                self.assertIsNone(self.guard(f'git commit -m "Add parser" {redirect}', tool="PowerShell"))

    def test_path_next_to_a_redirect_is_denied(self):
        self.stage("parser.py", "x = 1\n")

        for paths in ["a.py 2>&1", "2>&1 a.py", "> log a.py", "-- a.py", "-- a.py > log", "-- > log a.py"]:
            with self.subTest(paths=paths):
                self.assert_denied(self.guard(f"git commit -m x {paths}"), "staging", "a path after the commit flags")

    def test_glob_in_front_of_a_bash_redirect_is_denied(self):
        self.stage("parser.py", "x = 1\n")

        for paths in ["*> log", "*>log", "-- *>log"]:
            with self.subTest(paths=paths):
                self.assert_denied(self.guard(f"git commit -m x {paths}"), "staging", "a path after the commit flags")

    def test_quoted_redirect_sign_is_message_text(self):
        self.set_knobs(dashes="off")
        self.stage("parser.py", "x = 1\n")

        self.assertIsNone(self.guard('git commit -m "> parser" 2>&1'))
        self.assert_denied(self.guard(f'git commit -m "> parser {DASH} now" 2>&1'), "message")
        self.assert_denied(self.guard('git commit -m ">" a.py'), "staging")

    def test_heredoc_message_next_to_a_redirect_is_read(self):
        self.set_knobs(trailers="off")
        self.stage("parser.py", "x = 1\n")

        for opener in ["<<'EOF' 2>&1", "> log <<'EOF'"]:
            with self.subTest(opener=opener):
                self.assertIsNone(self.guard(f"git commit -F - {opener}\nAdd parser\nEOF"))
                self.assert_denied(self.guard(f"git commit -F - {opener}\nAdd parser\n\n{TRAILER}\nEOF"), "trailer")

    def test_default_never_stage_path_is_denied(self):
        self.stage(".env", "TOKEN=1\n")

        self.assert_denied(self.guard(), ".env")

    # The repo adds its own paths in .git/work-loop/never-stage, 1 pattern per line.
    def test_repo_never_stage_pattern_is_denied(self):
        os.makedirs(os.path.join(self.repo, ".git", "work-loop"), exist_ok=True)
        self.write(".git/work-loop/never-stage", "# local files\n.scratch/\n*.local.json\n")

        for name in [".scratch/plan.md", "config/app.local.json"]:
            with self.subTest(name=name):
                self.git("reset", "-q")
                self.stage(name, "x\n")
                self.assert_denied(self.guard(), name)

    # A pattern without a slash matches at any depth, like in a .gitignore file.
    def test_never_stage_pattern_with_a_leading_slash_matches_only_in_the_repo_root(self):
        self.write(".git/work-loop/never-stage", "/notes.txt\n/build/\n")
        self.stage("src/notes.txt", "x\n")
        self.stage("src/build/out.txt", "x\n")
        self.assertIsNone(self.guard())

        for name in ["notes.txt", "build/out.txt"]:
            with self.subTest(name=name):
                self.git("reset", "-q")
                self.stage(name, "x\n")
                self.assert_denied(self.guard(), name)

    def test_path_outside_the_patterns_passes(self):
        os.makedirs(os.path.join(self.repo, ".git", "work-loop"), exist_ok=True)
        self.write(".git/work-loop/never-stage", ".scratch/\n")
        self.stage("src/scratch.py", "x = 1\n")

        self.assertIsNone(self.guard())

    # At docs on, source without a doc change is denied.
    def test_source_without_docs_is_denied_at_docs_on(self):
        self.set_knobs(docs="on")
        self.stage("parser.py", "x = 1\n")

        self.assert_denied(self.guard(), "docs", "ledger.js")

    def test_ledger_reason_clears_the_docs_check(self):
        self.set_knobs(docs="on")
        self.stage("parser.py", "x = 1\n")
        subprocess.run([NODE, LEDGER, "add", "docs", "none: internal refactor"], cwd=self.repo, env=self.env,
                       check=True, capture_output=True)

        self.assertIsNone(self.guard())

    # A ledger record from before the last commit doesn't count for this one.
    def test_ledger_reason_of_an_earlier_commit_doesnt_count(self):
        self.set_knobs(docs="on")
        subprocess.run([NODE, LEDGER, "add", "docs", "none: internal refactor"], cwd=self.repo, env=self.env,
                       check=True, capture_output=True)
        self.stage("a.md", "A\n")
        self.git("commit", "-q", "-m", "Add a")
        self.stage("parser.py", "x = 1\n")

        self.assert_denied(self.guard(), "docs")

    # The work-loop workflows write the docs record, so its form has to clear this check.
    def test_docs_record_of_the_workflows_clears_the_docs_check(self):
        self.set_knobs(docs="on")
        self.stage("parser.py", "x = 1\n")
        replies = polished(docs=[{"file": "CHANGELOG.md", "none": "internal refactor"}])
        self.ledger("docs", proof(run(replies=replies), "docs"))

        self.assertIsNone(self.guard())

    # A fix before the PR is a fixup of the commit it repairs, and it goes through the same checks.
    def test_fixup_commit_is_checked_like_any_commit(self):
        self.set_knobs(docs="on")
        self.stage("parser.py", "x = 1\n")

        self.assert_denied(self.guard("git commit --fixup HEAD"), "docs")

    def test_fixup_with_a_ledger_reason_passes_the_docs_check(self):
        self.set_knobs(docs="on")
        self.stage("parser.py", "x = 1\n")
        self.ledger("docs", "none: fixup of a1b2c3d, the changelog entry still fits")

        self.assertIsNone(self.guard("git commit --fixup HEAD"))

    # A rebuild of the branch commits each folded commit again on a new HEAD, and the docs reason is written again.
    def test_reflow_record_passes_the_docs_check_of_a_rebuilt_commit(self):
        self.set_knobs(docs="on")
        self.stage("parser.py", "x = 1\n")
        self.ledger("docs", "none: reflow of a1b2c3d")

        self.assertIsNone(self.guard("git commit -C a1b2c3d"))
        self.assertIsNone(self.guard('git commit --amend -m "Add the export command"'))

    def test_rebuilt_commit_without_a_record_is_denied_at_docs_on(self):
        self.set_knobs(docs="on")
        self.stage("parser.py", "x = 1\n")

        self.assert_denied(self.guard("git commit -C a1b2c3d"), "docs")

    # Docs is a pass of Harden and never a skipped stage, so only a `docs: none: <reason>` record is a reason.
    def test_skip_record_doesnt_clear_the_docs_warning_at_docs_repo(self):
        self.stage("CHANGELOG.md", "# Changelog\n")
        self.git("commit", "-q", "-m", "Add changelog")
        self.stage("parser.py", "x = 1\n")
        self.ledger("skip", "docs: no doc affected")

        self.assert_warned(self.guard(), "docs")

    def test_skip_record_doesnt_clear_the_docs_check_at_docs_on(self):
        self.set_knobs(docs="on")
        self.stage("parser.py", "x = 1\n")
        self.ledger("skip", "docs: no doc affected")

        self.assert_denied(self.guard(), "docs")

    def test_skip_record_of_another_stage_doesnt_clear_the_docs_check(self):
        self.set_knobs(docs="on")
        self.stage("parser.py", "x = 1\n")
        self.ledger("skip", "fix: no findings")

        self.assert_denied(self.guard(), "docs")

    def test_ledger_record_without_a_reason_doesnt_count(self):
        self.set_knobs(docs="on")
        self.stage("parser.py", "x = 1\n")
        subprocess.run([NODE, LEDGER, "add", "docs", "none:"], cwd=self.repo, env=self.env, capture_output=True)

        self.assert_denied(self.guard(), "docs")

    def test_source_with_a_doc_change_passes(self):
        self.set_knobs(docs="on")
        self.stage("parser.py", "x = 1\n")
        self.stage("CHANGELOG.md", "# Changelog\n\n- Add parser.\n")

        self.assertIsNone(self.guard())

    # Test-only and CI-only commits don't need docs.
    def test_test_and_ci_only_commits_pass(self):
        self.set_knobs(docs="on")

        for name in ["tests/test_parser.py", "src/parser.test.ts", "Parser.Tests/ParserTests.cs",
                     ".github/workflows/ci.yml"]:
            with self.subTest(name=name):
                self.git("reset", "-q")
                self.stage(name, "x\n")
                self.assertIsNone(self.guard())

    # Lock files, dotfile config and license files never need a doc change, so they aren't logged as slips either.
    def test_lock_dotfile_and_license_commits_pass(self):
        self.set_knobs(docs="on")

        for name in [".gitignore", "package-lock.json", ".editorconfig", "LICENSE", "web/yarn.lock"]:
            with self.subTest(name=name):
                self.git("reset", "-q")
                self.stage(name, "x\n")
                self.assertIsNone(self.guard())
        self.assertEqual(self.slips(), [])

    # The default docs value `repo` turns the check on when the repo keeps a changelog, and there it only warns.
    def test_source_without_docs_warns_at_docs_repo(self):
        self.stage("CHANGELOG.md", "# Changelog\n")
        self.git("commit", "-q", "-m", "Add changelog")
        self.stage("parser.py", "x = 1\n")

        self.assert_warned(self.guard(), "docs", "ledger.js")

    def test_docs_repo_finds_the_changelog_from_a_subfolder(self):
        self.set_knobs(docs="repo")
        self.stage("CHANGELOG.md", "# Changelog\n")
        self.git("commit", "-q", "-m", "Add changelog")
        self.stage("src/parser.py", "x = 1\n")

        self.assert_warned(self.guard(cwd=os.path.join(self.repo, "src")), "docs")

    def test_docs_repo_is_off_without_a_changelog(self):
        self.set_knobs(docs="repo")
        self.stage("parser.py", "x = 1\n")

        self.assertIsNone(self.guard())

    def test_docs_off_skips_the_check(self):
        self.set_knobs(docs="off")
        self.stage("parser.py", "x = 1\n")

        self.assertIsNone(self.guard())

    def sync_list(self, *lines):
        self.write(".git/work-loop/sync", "".join(line + "\n" for line in lines))

    # The repo lists what has to stay in sync in .git/work-loop/sync, 1 item per line.
    def test_sync_item_without_a_change_or_reason_is_denied(self):
        self.sync_list("# comment", "", "changelog.md", "docs of other types")

        for docs in ["repo", "on"]:
            with self.subTest(docs=docs):
                self.set_knobs(docs=docs)
                self.stage("parser.py", "x = 1\n")

                output = self.guard()

                self.assert_denied(output, f'node "{LEDGER}" add sync "changelog.md: none: <reason>"',
                                   f'node "{LEDGER}" add sync "docs of other types: none: <reason>"')
                self.assertIn("Stage a change to each item, or record an answer in its own command before the commit:",
                              output["permissionDecisionReason"])
                self.assertEqual(output["permissionDecisionReason"].count("- sync:"), 1)
                self.assertNotIn("comment", output["permissionDecisionReason"])

    def test_staged_change_answers_a_sync_item(self):
        self.sync_list("changelog.md", "docs/")
        self.stage("parser.py", "x = 1\n")
        self.stage("changelog.md", "# Changelog\n")

        output = self.guard()

        self.assert_denied(output, "docs/: none:")
        self.assertNotIn("changelog.md", output["permissionDecisionReason"])
        self.stage("docs/parser.md", "# Parser\n")
        self.assertIsNone(self.guard())

    def test_ledger_record_answers_a_sync_item(self):
        self.sync_list("readme.md", "docs of other types", "lib/c++ (old)")
        self.stage("parser.py", "x = 1\n")
        self.ledger("sync", "readme.md: none: internal rename")
        self.ledger("sync", "docs of other types: checked Parser and Lexer")

        self.assert_denied(self.guard(), "lib/c++ (old): none:")
        self.ledger("sync", "lib/c++ (old): none: internal rename")
        self.assertIsNone(self.guard())

    def test_none_without_a_reason_doesnt_answer_a_sync_item(self):
        self.sync_list("readme.md")
        self.stage("parser.py", "x = 1\n")

        for answer in ["none:", "none", "none: undefined"]:
            with self.subTest(answer=answer):
                self.ledger("sync", f"readme.md: {answer}")
                self.assert_denied(self.guard(), "readme.md: none: <reason>")

        self.ledger("sync", "readme.md: reworded")
        self.assertIsNone(self.guard())

    # The guard and the workflows both read the items of the list and the form of a `sync` record.
    def test_sync_records_of_a_workflow_answer_the_list(self):
        lines = ["readme.md", "  docs/guide.md\t<-  *.py ", "docs of `Parser`, other: types <- new files"]
        self.sync_list(*lines)
        self.stage("parser.py", "x = 1\n")
        self.assert_denied(self.guard(), "readme.md: none:", "docs/guide.md: none:", "other: types: none:")

        docs = [{"file": "/repo/readme.md", "none": "internal rename"}, {"file": "docs/guide.md", "none": "no new option"},
                {"file": "docs of `Parser`, other: types", "none": "checked Parser"}]
        for record in run("commit-m", sync=lines, replies=polished(docs=docs))["result"]["records"]:
            self.ledger(record["stage"], record["proof"])
        self.assertIsNone(self.guard())

    def test_ledger_record_that_doesnt_fit_the_sync_item_doesnt_count(self):
        self.sync_list("readme.md")
        self.stage("parser.py", "x = 1\n")

        for stage, text in [("sync", "readme.md:"), ("sync", "readmeXmd: none: internal rename"),
                            ("sync", "docs/readme.md: none: internal rename"),
                            ("docs", "readme.md: none: internal rename"), ("docs", "none: internal rename")]:
            with self.subTest(stage=stage, text=text):
                self.ledger(stage, text)
                self.assert_denied(self.guard(), "readme.md")

    def test_sync_record_of_an_earlier_commit_doesnt_count(self):
        self.sync_list("readme.md")
        self.ledger("sync", "readme.md: none: internal rename")
        self.stage("a.md", "A\n")
        self.git("commit", "-q", "-m", "Add a")
        self.stage("parser.py", "x = 1\n")

        self.assert_denied(self.guard(), "readme.md")

    def test_sync_item_with_a_path_trigger_applies_to_matching_paths(self):
        self.sync_list("readme.md <- skills/")
        self.stage("parser.py", "x = 1\n")

        self.assertIsNone(self.guard())
        self.stage("skills/parse.md", "# Parse\n")
        self.assert_denied(self.guard(), '"readme.md: none: <reason>"')

    def test_sync_item_with_a_path_trigger_applies_to_both_paths_of_a_rename(self):
        self.sync_list("old.txt <- skills/", "new.txt <- lib/")
        self.stage("skills/parser.py", "x = 1\n")
        self.git("commit", "-q", "-m", "Add parser")
        os.makedirs(os.path.join(self.repo, "lib"))
        self.git("mv", "skills/parser.py", "lib/parser.py")

        self.assert_denied(self.guard(), "old.txt", "new.txt")

    def test_new_files_trigger_applies_to_added_deleted_and_renamed_files(self):
        self.sync_list("settings.json <- new files")
        self.stage("parser.py", "x = 1\n")
        self.assert_denied(self.guard(), "settings.json")
        self.git("commit", "-q", "-m", "Add parser")

        self.stage("parser.py", "x = 2\n")
        self.assertIsNone(self.guard())

        self.git("reset", "-q", "--hard")
        self.git("mv", "parser.py", "lexer.py")
        self.assert_denied(self.guard(), "settings.json")

        self.git("reset", "-q", "--hard")
        self.git("rm", "-q", "parser.py")
        self.assert_denied(self.guard(), "settings.json")

    def test_new_files_trigger_works_in_any_case(self):
        self.sync_list("settings.json <- New Files")
        self.stage("parser.py", "x = 1\n")

        self.assert_denied(self.guard(), "settings.json")

    def test_sync_item_without_a_trigger_passes_without_a_source_change(self):
        self.sync_list("changelog.md")
        self.stage("guide.md", "# Guide\n")
        self.stage("tests/test_parser.py", "x = 1\n")

        self.assertIsNone(self.guard())

    def test_sync_target_on_2_lines_is_listed_once(self):
        self.sync_list("readme.md", "readme.md <- new files")
        self.stage("parser.py", "x = 1\n")

        output = self.guard()

        self.assert_denied(output)
        self.assertEqual(output["permissionDecisionReason"].count("readme.md: none:"), 1)

    def test_docs_off_skips_the_sync_list(self):
        self.set_knobs(docs="off")
        self.sync_list("changelog.md")
        self.stage("parser.py", "x = 1\n")

        self.assertIsNone(self.guard())

    def test_sync_list_replaces_the_docs_check(self):
        self.set_knobs(docs="on")
        self.sync_list("settings.json <- skills/")
        self.stage("parser.py", "x = 1\n")

        self.assertIsNone(self.guard())

    def test_empty_sync_list_keeps_the_docs_check(self):
        self.set_knobs(docs="on")
        self.sync_list("# nothing yet", "")
        self.stage("parser.py", "x = 1\n")

        self.assert_denied(self.guard(), "- docs: ")

    def test_worktree_uses_the_sync_list_of_its_main_repo(self):
        self.sync_list("changelog.md")
        worktree = os.path.join(self.data, "worktree")
        self.git("worktree", "add", "-q", worktree)
        with open(os.path.join(worktree, "parser.py"), "w", encoding="utf-8") as file:
            file.write("x = 1\n")
        self.git("-C", worktree, "add", "parser.py")

        self.assert_denied(self.guard(cwd=worktree), "changelog.md")

    # The shell would run `Parser` and expand $HOME in a target that isn't escaped, so the record would never fit.
    def test_sync_command_escapes_what_the_shell_expands(self):
        self.sync_list('docs of `Parser`, "Lexer" and $HOME')
        self.stage("parser.py", "x = 1\n")

        for tool, target in [("Bash", r'docs of \`Parser\`, \"Lexer\" and \$HOME'),
                             ("PowerShell", 'docs of ``Parser``, `"Lexer`" and `$HOME')]:
            with self.subTest(tool=tool):
                self.assert_denied(self.guard(tool=tool), f'add sync "{target}: none: <reason>"')

        self.ledger("sync", 'docs of `Parser`, "Lexer" and $HOME: none: internal rename')
        self.assertIsNone(self.guard())

    def test_sync_list_with_a_bom_and_mixed_line_endings_is_read(self):
        self.write(".git/work-loop/sync", "\ufeff# comment\r\n\r\n  changelog.md\t<-  lib/  \r\nreadme.md <- skills/")
        self.stage("lib/parser.py", "x = 1\n")
        self.stage("skills/parser.py", "x = 1\n")

        output = self.guard()

        self.assert_denied(output, '"changelog.md: none: <reason>"', '"readme.md: none: <reason>"')
        self.assertNotIn("comment", output["permissionDecisionReason"])

    def test_sync_patterns_match_folders_wildcards_and_names_at_any_depth(self):
        self.sync_list("notes/*.md <- src/**/*.py", "index.txt <- main.js")
        self.stage("src/main.py", "x = 1\n")
        self.stage("other/src/core/main.py", "x = 1\n")
        self.assertIsNone(self.guard())

        self.stage("src/core/main.py", "x = 1\n")
        self.stage("web/main.js", "x = 1\n")
        self.stage("notes/old/core.md", "# Core\n")
        self.assert_denied(self.guard(), "notes/*.md: none:", "index.txt: none:")

        self.stage("notes/core.md", "# Core\n")
        self.stage("web/index.txt", "main\n")
        self.assertIsNone(self.guard())

    def test_sync_patterns_with_a_leading_slash_match_only_in_the_repo_root(self):
        self.sync_list("/readme.md", "index.txt <- /main.js")
        self.stage("web/main.js", "x = 1\n")
        self.stage("web/readme.md", "# Web\n")

        output = self.guard()

        self.assert_denied(output, '"/readme.md: none: <reason>"')
        self.assertNotIn("index.txt", output["permissionDecisionReason"])
        self.stage("readme.md", "# Readme\n")
        self.assertIsNone(self.guard())
        self.stage("main.js", "x = 1\n")
        self.assert_denied(self.guard(), "index.txt: none:")

    def test_sync_check_from_a_subfolder_reads_paths_from_the_repo_root(self):
        self.sync_list("docs/guide.md <- skills/")
        self.stage("skills/größe.py", "x = 1\n")
        folder = os.path.join(self.repo, "skills")

        self.assert_denied(self.guard(cwd=folder), "docs/guide.md")
        self.stage("docs/guide.md", "# Guide\n")
        self.assertIsNone(self.guard(cwd=folder))

    def test_sync_list_applies_to_the_first_commit(self):
        self.git("update-ref", "-d", "HEAD")
        self.sync_list("changelog.md <- new files")

        self.assert_denied(self.guard(), "changelog.md")
        self.ledger("sync", "changelog.md: none: nothing to release")
        self.assertIsNone(self.guard())

    def test_sync_target_that_starts_like_an_answered_one_stays_open(self):
        self.sync_list("docs", "docs of other types")
        self.stage("parser.py", "x = 1\n")
        self.ledger("sync", "docs of other types: checked Parser")

        output = self.guard()

        self.assert_denied(output, '"docs: none: <reason>"')
        self.assertNotIn("docs of other types", output["permissionDecisionReason"])

    def test_sync_finding_goes_to_the_slip_log(self):
        self.sync_list("changelog.md", "readme.md")
        self.stage("parser.py", "x = 1\n")

        self.guard()

        self.assertEqual([(slip["rule"], slip["kind"]) for slip in self.slips()], [("sync", "hard")])

    # The repo's knobs win over the user's defaults in the plugin data folder.
    def test_repo_knobs_win_over_user_knobs(self):
        with open(os.path.join(self.data, "knobs.json"), "w", encoding="utf-8") as file:
            json.dump({"docs": "on"}, file)
        self.stage("parser.py", "x = 1\n")

        self.assert_denied(self.guard(), "docs")
        self.set_knobs(docs="off")
        self.assertIsNone(self.guard())

    # Every finding goes to the slip log, hard when it denies and soft when it warns.
    def test_findings_go_to_the_slip_log(self):
        self.stage("CHANGELOG.md", "# Changelog\n")
        self.git("commit", "-q", "-m", "Add changelog")
        self.stage("parser.py", "x = 1\n")
        self.stage(".env", "TOKEN=1\n")

        self.guard()

        kinds = sorted((slip["rule"], slip["kind"]) for slip in self.slips())
        self.assertEqual(kinds, [("docs", "soft"), ("never-stage", "hard")])
        self.assertTrue(all(slip["check"] == "commit" and "time" in slip for slip in self.slips()))

    # `git -C <repo>` and a leading `cd <repo> &&` check that repo, wherever the session is.
    def test_commit_in_another_folder_checks_that_repo(self):
        self.stage(".env", "TOKEN=1\n")
        elsewhere = self.data

        self.assert_denied(self.guard(f'git -C "{self.repo}" commit -m "Add env"', cwd=elsewhere), ".env")
        self.assert_denied(self.guard(f'cd "{self.repo}" && git commit -m "Add env"', cwd=elsewhere), ".env")

    def test_cd_in_a_subshell_does_not_change_the_checked_repo(self):
        self.stage(".env", "TOKEN=1\n")

        for command in [f'(cd "{self.data}" && ls); git commit -m "Add env"',
                        f'x=$(ls; cd "{self.data}"); git commit -m "Add env"',
                        'x=$(ls; git commit -m "Add env")']:
            with self.subTest(command=command):
                self.assert_denied(self.guard(command), ".env")
        self.assertIsNone(self.guard(f'(cd "{self.repo}" && ls); git commit -m "Add env"', cwd=self.data))

    def test_powershell_commit_is_checked(self):
        self.stage(".env", "TOKEN=1\n")

        self.assert_denied(self.guard(tool="PowerShell"), ".env")

    # A PowerShell here-string ends only at `'@` on its own line, so an apostrophe inside doesn't end it.
    def test_powershell_here_string_message_is_checked(self):
        self.set_knobs(dashes="off", trailers="off")
        self.stage("parser.py", "x = 1\n")

        dash = self.guard(f"git commit -m @'\nAdd parser that doesn't stop {DASH} now\n'@", tool="PowerShell")
        trailer = self.guard(f"git commit -m @\"\nAdd parser that doesn't stop\n\n{TRAILER}\n\"@", tool="PowerShell")
        clean = self.guard("git commit -m @'\nAdd parser that doesn't stop\n'@", tool="PowerShell")

        self.assert_denied(dash, "prose check", "message")
        self.assert_denied(trailer, "trailer")
        self.assertIsNone(clean)

    def test_powershell_trailer_after_an_escaped_line_break_is_denied(self):
        self.set_knobs(trailers="off", signoff="off")
        self.stage("parser.py", "x = 1\n")

        for line, knob in [(CO_AUTHOR, "trailers"), (SIGN_OFF, "signoff")]:
            for command in [f'git commit -m "Add parser`n`n{line}"',
                            f'git commit -m "Add parser`r`n`r`n{line}"',
                            f'git commit -m @"\nAdd parser`n`n{line}\n"@',
                            f'$message = "Add parser`n`n{line}"; git commit -m $message']:
                with self.subTest(command=command):
                    self.assert_denied(self.guard(command, tool="PowerShell"), "trailer", f"`{knob} off`")

    # PowerShell doubles a quote to escape it and keeps backslashes as they are.
    def test_powershell_quotes_and_paths(self):
        self.set_knobs(dashes="off")
        self.stage(".env", "TOKEN=1\n")
        elsewhere = self.data

        self.assert_denied(self.guard(f"git commit -m 'It''s fine {DASH} really'", tool="PowerShell"), "message")
        self.assert_denied(self.guard(f"git -C {self.repo} commit -m 'Add env'", tool="PowerShell", cwd=elsewhere),
                           ".env")

    # Claude Code writes Bash commit messages as a heredoc inside `$(cat ...)`.
    def test_cat_heredoc_message_is_checked(self):
        self.set_knobs(dashes="off", trailers="off")
        self.stage("parser.py", "x = 1\n")
        form = "git commit -m \"$(cat <<'EOF'\n{}\nEOF\n)\""

        self.assertIsNone(self.guard(form.format("Add parser\n\nIt reads 1 line.")))
        self.assert_denied(self.guard(form.format(f"Add parser {DASH} now")), "prose check", "message")
        self.assert_denied(self.guard(form.format(f"Add parser\n\n{TRAILER}")), "trailer")

    # A heredoc that writes a file isn't a command, also without a space before `<<`.
    def test_heredoc_body_is_not_a_command(self):
        self.set_knobs(dashes="off")
        self.stage("parser.py", "x = 1\n")

        for start in ["cat <<'EOF' > run.sh", "cat<<'EOF' > run.sh"]:
            with self.subTest(start=start):
                self.assertIsNone(self.guard(f'{start}\ngit commit -m "x {DASH} y"\nEOF'))

    # Subshells, groups, conditions, wrappers and git's own options still lead to the commit.
    def test_wrapped_commits_are_checked(self):
        self.stage(".env", "TOKEN=1\n")

        for command in ['(git commit -m "Add env")', '{ git commit -m "Add env"; }',
                        'if true; then git commit -m "Add env"; fi', 'env GIT_TRACE=0 git commit -m "Add env"',
                        'GIT_TRACE=0 git commit -m "Add env"', 'command git commit -m "Add env"',
                        'git --git-dir .git commit -m "Add env"', 'git -c user.name=Test commit -m "Add env"']:
            with self.subTest(command=command):
                self.assert_denied(self.guard(command), ".env")

    # Without the prose check script the other checks still run.
    def test_missing_prose_check_skips_only_the_prose_check(self):
        self.set_knobs(dashes="off")
        skills = os.path.dirname(os.path.dirname(SCRIPTS))
        copy = os.path.join(self.data, "skills", "work-loop", "scripts")
        for skill, name in [("work-loop", "commit-guard.js"), ("work-loop", "command-hook.js"),
                            ("work-loop", "ledger.js"), ("work-ethic", "knobs.js"),
                            ("terse-replies", "terse-reminder.js")]:
            folder = os.path.join(self.data, "skills", skill, "scripts")
            os.makedirs(folder, exist_ok=True)
            shutil.copy(os.path.join(skills, skill, "scripts", name), folder)
        self.stage("notes.md", f"A {DASH} B\n")
        self.stage(".env", "TOKEN=1\n")
        event = {"cwd": self.repo, "tool_name": "Bash", "tool_input": {"command": 'git commit -m "Add notes"'}}

        result = subprocess.run([NODE, os.path.join(copy, "commit-guard.js")], input=json.dumps(event),
                                capture_output=True, encoding="utf-8", env=self.env)

        reason = json.loads(result.stdout)["hookSpecificOutput"]["permissionDecisionReason"]
        self.assertIn(".env", reason)
        self.assertNotIn("prose check", reason)

    # Without Python on the path the other checks still run.
    def test_missing_python_skips_only_the_prose_check(self):
        self.set_knobs(dashes="off")
        folders = {os.path.dirname(shutil.which(name)) for name in ["node", "git"]}
        if any(shutil.which(name, path=os.pathsep.join(folders)) for name in ["python", "python3"]):
            self.skipTest("python sits next to node or git")
        self.stage("notes.md", f"A {DASH} B\n")
        self.stage(".env", "TOKEN=1\n")
        self.env["PATH"] = os.pathsep.join(folders)

        output = self.guard()

        self.assert_denied(output, ".env")
        self.assertNotIn("prose check", output["permissionDecisionReason"])

    def test_other_tools_pass(self):
        self.stage(".env", "TOKEN=1\n")

        self.assertIsNone(self.guard(tool="Write"))

    def test_bad_input_is_ignored(self):
        self.assertIsNone(self.guard(raw="not json"))
        self.assertIsNone(self.guard(raw=json.dumps({"tool_name": "Bash"})))

    def test_folder_outside_a_repo_passes(self):
        self.assertIsNone(self.guard(cwd=self.data))


class RunByName(unittest.TestCase):
    # CI runs the folder, but a single test also gets run by its dotted name from the repo root.
    def test_test_that_uses_the_workflows_runs_by_its_dotted_name(self):
        name = "tests.test_commit_guard.CommitGuard.test_docs_record_of_the_workflows_clears_the_docs_check"
        result = subprocess.run([sys.executable, "-m", "unittest", name], cwd=ROOT, capture_output=True,
                                encoding="utf-8")

        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
