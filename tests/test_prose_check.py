"""Tests for skills/repo-writing/scripts/prose_check.py, run with `python3 -m unittest`."""

import glob
import importlib.util
import io
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

SCRIPT = os.path.join(os.path.dirname(__file__), "..", "skills", "repo-writing", "scripts", "prose_check.py")
KNOBS = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "skills", "work-ethic", "scripts", "knobs.js"))
RULES = os.path.join(os.path.dirname(__file__), "..", "skills", "repo-writing", "vale", "styles", "Tells")
# The Vale of the machine, or a stand-in that prints an empty result. The script stops without Vale, so the tests
# of its own rules need one.
VALE = os.environ.get("VALE") or shutil.which("vale")
STAND_IN = None


def setUpModule():
    global VALE, STAND_IN
    if VALE:
        return
    STAND_IN = tempfile.mkdtemp()
    if sys.platform == "win32":
        VALE = os.path.join(STAND_IN, "vale.bat")
        script = "@echo {}\n"
    else:
        VALE = os.path.join(STAND_IN, "vale")
        script = "#!/bin/sh\necho '{}'\n"
    with open(VALE, "w", encoding="utf-8", newline="\n") as file:
        file.write(script)
    os.chmod(VALE, os.stat(VALE).st_mode | stat.S_IEXEC)


def tearDownModule():
    if STAND_IN:
        shutil.rmtree(STAND_IN, ignore_errors=True)


def write_knobs(folder, knobs):
    """Writes a knobs file. A string goes in as it is, for a broken file."""
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, "knobs.json"), "w", encoding="utf-8") as file:
        file.write(knobs if isinstance(knobs, str) else json.dumps(knobs))


def run_process(*args, stdin=None, cwd=None, env=None, knobs=None):
    """Runs the script with the Vale of the tests unless `env` is given.

    The user file has `knobs`. Without a `cwd` the script runs outside a repo, so it never reads the machine's knobs.
    """
    if env is None:
        env = dict(os.environ, VALE=VALE)
    with tempfile.TemporaryDirectory() as data:
        write_knobs(data, knobs or {})
        return subprocess.run([sys.executable, "-I", SCRIPT, *args], input=stdin, capture_output=True,
                              cwd=cwd or data, env=dict(env, CLAUDE_PLUGIN_DATA=data, LOTER_DATA=""), encoding="utf-8")


def run(*args, **options):
    result = run_process(*args, **options)
    return result.returncode, result.stdout


def git(cwd, *args):
    # Sets an identity because CI runners don't have a git user configured.
    subprocess.run(["git", "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false", "-c", "user.name=test",
                    "-c", "user.email=test@example.com", *args],
                   cwd=cwd, check=True, capture_output=True)


CO_AUTHOR = "Co-Authored-By: someone <a@b.c>"
GENERATED = "Generated with [Claude Code](https://claude.com/claude-code)"
SIGN_OFF = "Signed-off-by: someone <a@b.c>"

NO_DASHES = {"dashes": "off"}

# Each knob gets the value that turns its rules on, the other value and a text for each finding.
PICKED = {
    "dashes": ("off", "on", {"the scan — then it stops": "hard: em or en dash",
                             "pages 3–4": "hard: em or en dash",
                             "the scan -- then it stops": "hard: double hyphen used as a dash"}),
    "curly-quotes": ("off", "on", {"it’s fine": "hard: curly quote"}),
    "trailers": ("off", "on", {CO_AUTHOR: "hard: trailer", GENERATED: "hard: trailer"}),
    "signoff": ("off", "on", {SIGN_OFF: "hard: sign-off"}),
    "spelling": ("american", "british", {"otherwise we initialise it": "check: British spelling"}),
    "runtime-subjects": ("off", "on", {"make the parser fail on an empty file":
                                       "warn: subject with a run-time verb"}),
}


class PickedRules(unittest.TestCase):
    def test_em_dash_passes_without_a_saved_choice(self):
        self.assertEqual(run("--text", "the scan — then it stops"), (0, "0 hard, 0 to check\n"))

    def test_each_rule_follows_its_own_knob(self):
        others = {knob: on for knob, (on, _, _) in PICKED.items()}
        for knob, (on, off, texts) in PICKED.items():
            for text, finding in texts.items():
                with self.subTest(knob=knob, text=text):
                    code, out = run("--text", text, knobs={knob: on})
                    self.assertIn(f"<text>:1: {finding}: {text} (`{knob} {on}`)\n", out)
                    self.assertEqual(code, 1 if finding.startswith("hard") else 0)
                    for knobs in [dict(others, **{knob: off}), {}]:
                        code, out = run("--text", text, knobs=knobs)
                        self.assertEqual(code, 0)
                        self.assertNotIn(finding, out)

    def test_every_mode_follows_the_knobs(self):
        with tempfile.TemporaryDirectory() as repo:
            git(repo, "init", "-q")
            draft = os.path.join(repo, "draft.md")
            with open(draft, "w", encoding="utf-8", newline="\n") as file:
                file.write("It’s fine.\n")
            git(repo, "add", "draft.md")

            for args, stdin in [([draft], None), ([], "It’s fine.\n"), (["--text", "It’s fine."], None),
                                (["--staged"], None)]:
                with self.subTest(args=args):
                    self.assertEqual(run(*args, stdin=stdin, cwd=repo)[0], 0)
                    code, out = run(*args, stdin=stdin, cwd=repo, knobs={"curly-quotes": "off"})
                    self.assertEqual(code, 1)
                    self.assertIn(":1: hard: curly quote", out)

    def test_repo_file_wins_over_the_user_file(self):
        with tempfile.TemporaryDirectory() as repo:
            git(repo, "init", "-q")
            subfolder = os.path.join(repo, "docs")
            os.makedirs(subfolder)
            # The user file counts when the repo file is broken or has a value the knob doesn't take.
            for repo_knobs, user_knobs, code in [({"dashes": "on"}, {"dashes": "off"}, 0),
                                                 ({"dashes": "off"}, {"dashes": "on"}, 1),
                                                 ({"dashes": "off"}, {}, 1),
                                                 ({"signoff": "off"}, {"dashes": "off"}, 1),
                                                 ({"dashes": "never"}, {"dashes": "off"}, 1),
                                                 ("{broken", {"dashes": "off"}, 1)]:
                write_knobs(os.path.join(repo, ".git", "work-loop"), repo_knobs)
                with self.subTest(repo=repo_knobs, user=user_knobs):
                    result = run("--text", "the scan — then", cwd=subfolder, knobs=user_knobs)
                    self.assertEqual(result[0], code)

    def test_worktree_reads_the_knobs_of_its_repo(self):
        with tempfile.TemporaryDirectory() as folder:
            repo, worktree = os.path.join(folder, "repo"), os.path.join(folder, "worktree")
            os.makedirs(repo)
            git(repo, "init", "-q")
            git(repo, "commit", "-q", "--allow-empty", "-m", "x")
            git(repo, "worktree", "add", "-q", worktree)
            write_knobs(os.path.join(repo, ".git", "work-loop"), {"dashes": "off"})

            self.assertEqual(run("--text", "the scan — then", cwd=worktree)[0], 1)

    def test_value_counts_in_any_case_and_with_extra_spaces(self):
        self.assertEqual(run("--text", "the scan — then", knobs={"dashes": "  OFF "})[0], 1)

    def test_broken_user_file_counts_as_not_saved(self):
        for knobs in ["{broken", "[]", "null", '"dashes"', {"dashes": ["off"]}, {"dashes": False}, {"dashes": "never"}]:
            with self.subTest(knobs=knobs):
                result = run_process("--text", "the scan — then", knobs=knobs)
                self.assertEqual((result.returncode, result.stdout, result.stderr), (0, "0 hard, 0 to check\n", ""))

    # Python's JSON reader raises a RecursionError for this file, which isn't a ValueError.
    def test_deeply_nested_user_file_counts_as_not_saved(self):
        nested = "[" * 200_000 + "]" * 200_000
        result = run_process("--text", "the scan — then", knobs=f'{{"x": {nested}}}')
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, "0 hard, 0 to check\n", ""))

    def test_unreadable_or_unset_user_folder_counts_as_not_saved(self):
        with tempfile.TemporaryDirectory() as folder:
            os.makedirs(os.path.join(folder, "knobs.json"))
            env = dict(os.environ, VALE=VALE, LOTER_DATA="")
            env.pop("CLAUDE_PLUGIN_DATA", None)
            for extra in [{}, {"CLAUDE_PLUGIN_DATA": ""}, {"CLAUDE_PLUGIN_DATA": folder},
                          {"CLAUDE_PLUGIN_DATA": os.path.join(folder, "missing")}, {"LOTER_DATA": folder}]:
                with self.subTest(extra=list(extra.values())):
                    result = subprocess.run([sys.executable, "-I", SCRIPT, "--text", "the scan — then"], cwd=folder,
                                            env=dict(env, **extra), capture_output=True, encoding="utf-8")
                    self.assertEqual((result.returncode, result.stderr), (0, ""))

    def test_plugin_folder_wins_over_the_exported_folder(self):
        with tempfile.TemporaryDirectory() as folder:
            write_knobs(os.path.join(folder, "plugin"), {"dashes": "on"})
            write_knobs(os.path.join(folder, "exported"), NO_DASHES)
            for plugin, code in [("", 1), (os.path.join(folder, "plugin"), 0)]:
                with self.subTest(plugin=plugin):
                    env = dict(os.environ, VALE=VALE, CLAUDE_PLUGIN_DATA=plugin,
                               LOTER_DATA=os.path.join(folder, "exported"))
                    result = subprocess.run([sys.executable, "-I", SCRIPT, "--text", "the scan \u2014 then"], cwd=folder,
                                            env=env, capture_output=True, encoding="utf-8")
                    self.assertEqual(result.returncode, code, result.stderr)

    # knobs.js has its own list of the knobs and their values, so this saves every value with that script.
    @unittest.skipIf(shutil.which("node") is None, "node is not installed")
    def test_knobs_saved_by_the_knobs_script_are_followed(self):
        with tempfile.TemporaryDirectory() as repo:
            git(repo, "init", "-q")
            for knob, (on, off, texts) in PICKED.items():
                for value in (on, off):
                    subprocess.run(["node", KNOBS, "--data", os.path.join(repo, "data"), "set", knob, value],
                                   cwd=repo, check=True, capture_output=True)
                    for text, finding in texts.items():
                        with self.subTest(knob=knob, value=value, text=text):
                            self.assertEqual(finding in run("--text", text, cwd=repo)[1], value == on)

    def test_line_with_2_tells_only_gets_the_picked_one(self):
        text = "it’s a scan — then it stops"
        for knobs, rules in [({"dashes": "off"}, ["em or en dash"]), ({"curly-quotes": "off"}, ["curly quote"]),
                             ({"dashes": "off", "curly-quotes": "off"}, ["em or en dash", "curly quote"])]:
            with self.subTest(knobs=knobs):
                self.assertEqual(re.findall(r"hard: ([^:]+):", run("--text", text, knobs=knobs)[1]), rules)

    # A rule that is off doesn't raise the tells per 100 words either.
    def test_density_line_counts_only_the_picked_rules(self):
        draft = "The build caches the restore step — every time.\n"
        self.assertNotIn("tells: 1 in", run_file(draft)[1])
        self.assertIn("tells: 1 in", run_file(draft, knobs=NO_DASHES)[1])

    def test_staged_code_comment_follows_the_knobs(self):
        with tempfile.TemporaryDirectory() as repo:
            git(repo, "init", "-q")
            with open(os.path.join(repo, "a.py"), "w", encoding="utf-8", newline="\n") as file:
                file.write("x = 1  # sets the count \u2014 once\n")
            git(repo, "add", "a.py")

            self.assertEqual(run("--staged", cwd=repo)[0], 0)
            code, out = run("--staged", cwd=repo, knobs=NO_DASHES)
            self.assertEqual(code, 1)
            self.assertIn("a.py:1: hard: em or en dash", out)

    def test_nul_byte_fails_without_a_saved_choice(self):
        with tempfile.TemporaryDirectory() as repo:
            git(repo, "init", "-q")
            with open(os.path.join(repo, "a.md"), "wb") as file:
                file.write(b"The build caches the restore step.\0\n" + b"It reads 1 file.\n" * 4)
            git(repo, "add", "a.md")

            code, out = run("--staged", cwd=repo)

            self.assertEqual(code, 1)
            self.assertIn("a.md:0: hard: NUL byte in a text file", out)

    def test_generated_with_in_prose_passes(self):
        code, out = run("--text", "the bindings are generated with bindgen", knobs={"trailers": "off"})
        self.assertEqual(code, 0)
        self.assertIn("0 hard, 0 to check", out)

    def test_clean_subject_passes(self):
        self.assertEqual(run("--text", "add tick provider"), (0, "0 hard, 0 to check\n"))


class RunTimeSubjects(unittest.TestCase):
    RULE = "subject with a run-time verb"
    HINTS = {"runtime-subjects": "off"}

    def test_run_time_first_word_of_a_subject_is_a_warning_at_runtime_subjects_off(self):
        for subject in ("make reply-check fail on a long gate", "Allow empty files", "resolve field counts"):
            with self.subTest(subject=subject):
                self.assertEqual(run("--text", subject, knobs=self.HINTS),
                                 (0, f"<text>:1: warn: {self.RULE}: {subject} (`runtime-subjects off`)\n"
                                     "0 hard, 1 to check\n"))

    def test_subject_about_the_repo_passes(self):
        for subject in ("move the requires to the top", "add a skip flag", "use `make` for the build",
                        "keep the log", "run the tests on Mac", "maker notes", "make-check cleanup"):
            with self.subTest(subject=subject):
                self.assertNotIn(self.RULE, run("--text", subject, knobs=self.HINTS)[1])

    def test_verb_after_a_prefix_is_flagged(self):
        for prefix in ("fix: ", "feat(parser)!: ", "feat(item parser): ", "parser: ", "Fix: ", "src/parser.py, docs: "):
            with self.subTest(prefix=prefix):
                self.assertIn(self.RULE, run("--text", f"{prefix}skip empty files", knobs=self.HINTS)[1])
                self.assertNotIn(self.RULE, run("--text", f"{prefix}remove empty files", knobs=self.HINTS)[1])

    def test_scope_that_is_a_run_time_verb_passes(self):
        self.assertNotIn(self.RULE, run("--text", "make: add target", knobs=self.HINTS)[1])

    # Nobody can reword an autosquash subject because git finds its target by the rest of it.
    def test_autosquash_subject_passes(self):
        for prefix in ("fixup! ", "squash! ", "amend! ", "fixup! fixup! ", "fixup! fix(cli): "):
            with self.subTest(prefix=prefix):
                self.assertNotIn(self.RULE, run("--text", f"{prefix}skip empty files", knobs=self.HINTS)[1])

    def test_subject_written_by_git_passes(self):
        for subject in ("Merge branch 'make'", 'Revert "make the parser fail"', 'fixup! Revert "skip empty files"'):
            with self.subTest(subject=subject):
                self.assertNotIn(self.RULE, run("--text", subject, knobs=self.HINTS)[1])

    def test_only_the_picked_verbs_are_flagged(self):
        flagged = ["make", "Allow", "FAIL", "raise", "honor", "honour", "don't", "don\u2019t"]
        passed = ["use", "keep", "enable", "disable", "ignore", "require", "makes", "allowed", "dont"]
        module = load_script()
        for verb in flagged + passed:
            with self.subTest(verb=verb):
                findings = []
                module.check_subject(f"{verb} empty files", findings)
                self.assertEqual(len(findings), 0 if verb in passed else 1)

    # git drops the blank lines at the start of a message, so the subject is the first line with text.
    def test_subject_after_blank_lines_is_checked(self):
        out = run("--text", "\n  \nmake the parser fail\n\nskip it", knobs=self.HINTS)[1]

        self.assertIn(f"<text>:3: warn: {self.RULE}: make the parser fail (`runtime-subjects off`)\n", out)
        self.assertEqual(out.count(self.RULE), 1)

    def test_subject_after_leading_blanks_is_checked(self):
        self.assertIn(f"{self.RULE}: make the parser fail (`",
                      run("--text", "  make the parser fail", knobs=self.HINTS)[1])

    def test_empty_subject_passes(self):
        for subject in ("", "\n", "fixup! ", "fix: "):
            with self.subTest(subject=subject):
                code, out = run("--text", subject, knobs=self.HINTS)
                self.assertEqual((code, self.RULE in out), (0, False))

    def test_repo_pick_wins_over_the_user_pick(self):
        with tempfile.TemporaryDirectory() as repo:
            git(repo, "init", "-q")
            write_knobs(os.path.join(repo, ".git", "work-loop"), {"runtime-subjects": "on"})

            self.assertNotIn(self.RULE, run("--text", "make it fail", cwd=repo, knobs=self.HINTS)[1])

    def test_body_line_is_not_checked(self):
        self.assertNotIn(self.RULE, run("--text", "add parser\n\nmake it fail early", knobs=self.HINTS)[1])

    def test_drafts_and_staged_lines_are_not_checked(self):
        text = "Make the parser fail on an empty file.\n"
        with tempfile.TemporaryDirectory() as repo:
            git(repo, "init", "-q")
            path = os.path.join(repo, "draft.md")
            with open(path, "w", encoding="utf-8", newline="\n") as file:
                file.write(text)
            git(repo, "add", "draft.md")

            for args, stdin in [([path], None), ([], text), (["--staged"], None)]:
                with self.subTest(args=args):
                    self.assertNotIn(self.RULE, run(*args, stdin=stdin, cwd=repo, knobs=self.HINTS)[1])

    # It prints before the script stops because the commit guard reads this finding too.
    def test_finding_still_prints_without_vale(self):
        result = run_process("--text", "make it walk the tree", env=env_with(VALE=MISSING_VALE), knobs=self.HINTS)

        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout,
                         f"<text>:1: warn: {self.RULE}: make it walk the tree (`runtime-subjects off`)\n")


class CheckRules(unittest.TestCase):
    def test_banned_verbs_are_flagged(self):
        _, out = run("--text", "every match names one global and the walk lands there")
        self.assertIn("'name' as a verb", out)
        self.assertIn("'lands'", out)

    def test_american_spelling_passes(self):
        _, out = run("--text", "in favor of the color behavior", knobs={"spelling": "american"})
        self.assertEqual(out, "0 hard, 0 to check\n")

    def test_allowed_ise_words_pass(self):
        _, out = run("--text", "a surprising and promising result, the cruise ends", knobs={"spelling": "american"})
        self.assertEqual(out, "0 hard, 0 to check\n")

    def test_greeting_exclamation_passes(self):
        self.assertEqual(run("--text", "Hey! I closed mine in favor of yours.")[1], "0 hard, 0 to check\n")

    def test_claim_exclamation_is_flagged(self):
        self.assertIn("exclamation mark", run("--text", "This makes it much faster!")[1])

    def test_clipped_negation_is_flagged(self):
        for text in ("the repo has no samples folder", "the tests have no fixtures", "the old build had no cache",
                     "shares its config with no other service", "the search finds nothing", "it allocates nothing"):
            with self.subTest(text=text):
                self.assertIn("clipped negation", run("--text", text)[1])

    def test_negation_with_doesnt_passes(self):
        self.assertEqual(run("--text", "the repo doesn't have a samples folder")[1], "0 hard, 0 to check\n")

    def test_help_prints_usage(self):
        code, out = run("--help")
        self.assertEqual(code, 0)
        self.assertIn("Usage:", out)

    def test_code_spans_are_skipped(self):
        self.assertEqual(run("--text", "rename `names_lookup` to something")[1], "0 hard, 0 to check\n")


def load_script():
    spec = importlib.util.spec_from_file_location("prose_check", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_file(text, name="draft.md", **options):
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, name)
        with open(path, "w", encoding="utf-8", newline="\n") as file:
            file.write(text)
        return run(path, **options)


class SpecRules(unittest.TestCase):
    # Each rule gets 1 text it flags and 1 close text it lets through.
    CASES = {
        "copula dodge": ("`Cache` serves as a store for parsed files", "`Cache` keeps the parsed files"),
        "participle tail": ("It retries, ensuring delivery.", "It retries until the server answers."),
        "contrast frame": ("This isn't a cache, it's a ledger.", "This is a ledger of every write."),
        "triad": ("The parser is fast, safe and correct.", "It runs on Linux, Mac and Windows."),
        "fronted clause": ("Since the tests crash without a display, the run gets one.",
                           "The run gets a display because the tests crash without one."),
        "colon setup": ("The result: faster builds.", "Usage: run the script with a path."),
        "nominalization": ("It performs validation of the input.", "It checks the input."),
        "formal connective": ("Additionally, it caches the result.", "It also caches the result."),
        "significance claim": ("Retries play a key role in the client.", "The client retries 3 times."),
        "announcing intro": ("This section covers the config file.", "The config file is TOML."),
        "teaching tone": ("Please ensure that the path exists.", "The path doesn't exist."),
        "clause after ', and'": ("Everything is merged, and #172 fixed the reader.",
                                 "Everything is merged because #172 fixed the reader."),
        "'one' as a pronoun": ("Limit the rule to types that end with one", "Limit the rule to types that end with a noun"),
    }

    def test_each_rule_flags_its_tell_and_passes_the_plain_form(self):
        for rule, (bad, good) in self.CASES.items():
            with self.subTest(rule=rule):
                self.assertIn(rule, run("--text", bad)[1])
                self.assertNotIn(rule, run("--text", good)[1])

    def test_clause_after_comma_and_is_flagged_for_each_subject_form(self):
        for text in ("Here's some information, and that's the important bit.",
                     "The cache keeps 10 entries, and it clears on save.",
                     "The reader checks the cache first, and the writer waits.",
                     "The parser stops at `\\r`, and `Writer` does something else.",
                     "Tom's reader is fast, and Ann's reader is different."):
            with self.subTest(text=text):
                self.assertIn("clause after ', and'", run("--text", text)[1])

    def test_list_with_comma_before_the_last_item_passes(self):
        for text in ("It runs on Linux, Mac, and Windows.",
                     "Gets the error of the read, or null after a good read.",
                     "The tool reads the config, the cache, and the log of every run."):
            with self.subTest(text=text):
                self.assertNotIn("clause after ', and'", run("--text", text)[1])

    def test_one_as_a_pronoun_is_flagged(self):
        for text in ("Use the newer ones.", "Keep the first one and drop the rest.", "A type that ends with one."):
            with self.subTest(text=text):
                self.assertIn("'one' as a pronoun", run("--text", text)[1])

    def test_one_of_and_one_as_a_count_pass(self):
        for text in ("Pick one of the 3 files.", "It takes one more read.", "No one runs it."):
            with self.subTest(text=text):
                self.assertNotIn("'one' as a pronoun", run("--text", text)[1])

    def test_definition_first_is_a_fronted_clause(self):
        self.assertIn("fronted clause", run("--text", "`\\r` is a line ending and the parser stops there")[1])

    def test_list_of_longer_items_is_not_a_triad(self):
        self.assertNotIn("triad", run("--text", "a table of severity, location, finding and the input")[1])

    def test_could_not_in_a_quoted_error_is_not_a_hedge(self):
        self.assertNotIn("hedge stack", run_file('It prints "could not start" when the file may be gone.\n')[1])

    def test_talking_code_is_flagged_in_comments_only(self):
        with tempfile.TemporaryDirectory() as repo:
            git(repo, "init", "-q")
            with open(os.path.join(repo, "a.py"), "w", encoding="utf-8", newline="\n") as file:
                file.write("# The parser knows the width now.\nx = 1\n")
            with open(os.path.join(repo, "a.md"), "w", encoding="utf-8", newline="\n") as file:
                file.write("I know the width now.\n")
            git(repo, "add", "a.py", "a.md")

            _, out = run("--staged", cwd=repo)

            self.assertIn("a.py:1: check: code that talks or thinks", out)
            self.assertIn("a.py:1: check: 'now' in a comment", out)
            self.assertNotIn("a.md:1: check: code that talks", out)
            self.assertNotIn("a.md:1: check: 'now'", out)

    def test_skill_and_tells_files_get_only_the_hard_rules(self):
        text = "#" * 2 + " Heading\n\nThe build is robust and caches the restore step — every time.\n"
        for name in ("SKILL.md", "tells.md"):
            with self.subTest(name=name):
                code, out = run_file(text, name, knobs=NO_DASHES)
                self.assertEqual(code, 1)
                self.assertIn("hard: em or en dash", out)
                self.assertNotIn("jargon or sales word", out)
                self.assertNotIn("heading bigger than h3", out)

    def test_readme_path_with_backslashes_keeps_its_headings(self):
        findings = []
        load_script().check_line("docs\\README.md", 1, "## Usage", True, findings)
        self.assertEqual(findings, [])

    def test_staged_doc_file_keeps_its_h2_headings(self):
        with tempfile.TemporaryDirectory() as repo:
            git(repo, "init", "-q")
            with open(os.path.join(repo, "setup.md"), "w", encoding="utf-8", newline="\n") as file:
                file.write("## Usage\n\n## Big Heading Here\n")
            git(repo, "add", "setup.md")

            _, out = run("--staged", cwd=repo)

            self.assertNotIn("heading bigger than h3", out)
            self.assertIn("setup.md:3: check: Title Case heading", out)

    def test_markup_decoration_is_flagged(self):
        text = "#" * 2 + " Big Heading Here\n\n- **Speed:** it got faster\n"
        _, out = run_file(text)
        self.assertIn("draft.md:1: check: heading bigger than h3", out)
        self.assertIn("draft.md:1: check: Title Case heading", out)
        self.assertIn("draft.md:3: check: bold label bullet", out)

    def test_long_table_cell_is_flagged(self):
        cell = " ".join(["word"] * 26)
        self.assertIn("draft.md:3: check: long table cell", run_file(f"| a | b |\n|---|---|\n| x | {cell} |\n")[1])

    def test_table_cell_of_25_words_passes(self):
        cell = " ".join(["word"] * 25)
        self.assertNotIn("long table cell", run_file(f"| a | b |\n|---|---|\n| x | {cell} |\n")[1])


class Explain(unittest.TestCase):
    def test_explain_prints_the_row_of_the_rule(self):
        code, out = run("--explain", "participle tail")
        self.assertEqual(code, 0)
        self.assertIn("Level: Sentence", out)
        self.assertIn("Bad: ", out)
        self.assertIn("Good: ", out)

    def test_explain_prints_a_rule_that_its_knob_turned_off(self):
        off = {knob: value for knob, (_, value, _) in PICKED.items()}
        for _, _, texts in PICKED.values():
            for finding in texts.values():
                rule = finding.split(": ")[1]
                with self.subTest(rule=rule):
                    self.assertEqual(run("--explain", rule, knobs=off), run("--explain", rule))
                    self.assertEqual(run("--explain", rule, knobs=off)[0], 0)

    def test_explain_of_an_unknown_rule_fails(self):
        code, out = run("--explain", "no such rule")
        self.assertEqual(code, 1)
        self.assertIn("no such rule", out)

    def test_every_rule_has_a_row_in_tells(self):
        module = load_script()
        rules = [rule for rule, _ in module.HARD + module.CHECK + module.MARKDOWN + module.COMMENT_ONLY]
        rules += ["Tells." + os.path.basename(path)[:-4] for path in glob.glob(os.path.join(RULES, "*.yml"))]
        rules += [module.RUN_TIME_SUBJECT, "NUL byte in a text file", "long table cell",
                  "decision packed into 1 sentence", "hedge stack", "same skeleton in a row", "closing restatement",
                  "flat sentence length", "same verb in many sentences"]
        for rule in rules:
            with self.subTest(rule=rule):
                self.assertIsNotNone(module.explain(rule))


class ParagraphChecks(unittest.TestCase):
    def test_short_sentence_after_a_long_one_passes(self):
        text = "The importer reads every image in the folder and writes a thumbnail for every file on Linux. It stops.\n"
        self.assertIn("0 hard, 0 to check", run_file(text)[1])

    def test_decision_in_one_breath_is_flagged(self):
        text = ("Reads now format their message lazily, because failed reads are common in the scan loop and "
                "formatting the message is slow, which made every scan of a large file take twice as long.\n")
        self.assertIn("decision packed into 1 sentence", run_file(text)[1])

    def test_long_sentence_with_one_reason_passes(self):
        text = ("Failed reads don't format their message unless you ask for it, because formatting it made every "
                "scan of a large file in the loop about 100 nanoseconds slower than before.\n")
        self.assertNotIn("decision packed into 1 sentence", run_file(text)[1])

    def test_flat_sentence_length_is_flagged(self):
        text = ("The parser reads the header first and checks the magic bytes. "
                "Then it reads the table of contents into a small list. "
                "Each entry points at one block of data in the file. "
                "The reader skips any block whose type it doesn't know.\n")
        self.assertIn("flat sentence length", run_file(text)[1])

    def test_uneven_sentence_length_passes(self):
        text = ("The parser reads the header first. "
                "Then it reads the table of contents, which points at every block of data in the file. "
                "Each entry is 16 bytes. "
                "The reader skips any block whose type it doesn't know and logs the offset so you can find it.\n")
        self.assertNotIn("flat sentence length", run_file(text)[1])

    def test_same_first_word_three_times_is_flagged(self):
        text = "The cache keeps 10 entries. The reader checks it first. The writer clears it on save.\n"
        self.assertIn("same skeleton in a row", run_file(text)[1])

    def test_same_skeleton_run_is_reported_once(self):
        text = "The cache keeps 10 entries. The reader checks it first. The writer clears it. The log shows it.\n"
        self.assertEqual(run_file(text)[1].count("same skeleton in a row"), 1)

    def test_code_span_openers_are_not_the_same_skeleton(self):
        text = "`--staged` checks the diff. `--text` checks a subject. `--explain` prints a row.\n"
        self.assertNotIn("same skeleton in a row", run_file(text)[1])

    def test_comma_and_three_times_is_flagged(self):
        text = ("The cache keeps 10 entries, and it clears on save. A reader checks it first, and the writer waits. "
                "Each miss costs a read, and the log counts it.\n")
        self.assertIn("same skeleton in a row", run_file(text)[1])

    def test_comma_and_twice_passes(self):
        text = ("The cache keeps 10 entries, and it clears on save. A reader checks it first, and the writer waits. "
                "Each miss costs a read.\n")
        self.assertNotIn("same skeleton in a row", run_file(text)[1])

    def test_varied_openers_pass(self):
        text = "The cache keeps 10 entries. A read checks it first and the writer clears it on save.\n"
        self.assertNotIn("same skeleton in a row", run_file(text)[1])

    def test_same_verb_in_many_sentences_is_flagged(self):
        text = ("This repo has 3 packages. `core` has the parser. `cli` has the command line.\n\n"
                "The docs folder has the guides.\n")
        _, out = run_file(text)
        self.assertIn("same verb in many sentences: 'has' 4 times", out)

    def test_varied_verbs_pass(self):
        text = ("This repo has 3 packages. `core` contains the parser. `cli` is the command line.\n\n"
                "The guides are in the docs folder.\n")
        self.assertNotIn("same verb in many sentences", run_file(text)[1])

    def test_negated_have_and_have_to_are_not_counted(self):
        text = ("The repo does not have a config. Tools have to read flags. The tool doesn't have a cache. "
                "Scripts have to pass a path.\n")
        self.assertNotIn("same verb in many sentences", run_file(text)[1])

    def test_closing_restatement_is_flagged(self):
        text = "The build caches the restore step. This keeps the build fast.\n"
        self.assertIn("closing restatement", run_file(text)[1])

    def test_last_sentence_with_a_new_fact_passes(self):
        text = "The build caches the restore step. A clean build takes 4 minutes.\n"
        self.assertNotIn("closing restatement", run_file(text)[1])

    def test_hedge_stack_is_flagged(self):
        self.assertIn("hedge stack", run_file("This may potentially help in some setups.\n")[1])

    def test_one_hedge_passes(self):
        self.assertNotIn("hedge stack", run_file("This may help when the cache is cold.\n")[1])

    def test_sentences_in_a_list_or_table_are_not_joined(self):
        text = ("- The parser reads the header first and checks the magic bytes in it.\n"
                "- This keeps it fast.\n\n"
                "| a | b |\n|---|---|\n| The parser reads the header and checks the magic bytes in it. | This keeps it fast. |\n")
        self.assertNotIn("closing restatement", run_file(text)[1])

    def test_skill_and_tells_files_skip_the_paragraph_checks(self):
        text = "The build caches the restore step. This keeps the build fast.\n"
        for name in ("SKILL.md", "tells.md"):
            with self.subTest(name=name):
                self.assertNotIn("closing restatement", run_file(text, name)[1])

    def test_commit_subject_gets_the_paragraph_checks(self):
        self.assertIn("hedge stack", run("--text", "possibly fix what might break")[1])


class Density(unittest.TestCase):
    def test_file_gets_a_density_line(self):
        _, out = run_file("The build is robust. It caches the restore step and the test step.\n")
        self.assertIn("tells: 1 in 13 words, 7.7 per 100", out)

    def test_clean_file_gets_a_density_line(self):
        _, out = run_file("The build caches the restore step.\n")
        self.assertIn("tells: 0 in 6 words, 0.0 per 100", out)

    def test_layout_rules_do_not_count_as_tells(self):
        heading = "#" * 2
        text = (f"{heading} Install\n\nThe build caches the restore step.\n\n{heading} Usage\n\nRun the script.\n\n"
                f"{heading} License\n\nThe code is under the MIT license.\n")
        _, out = run_file(text)
        self.assertIn("heading bigger than h3", out)
        self.assertIn("tells: 0 in", out)

    def test_commit_subject_gets_no_density_line(self):
        self.assertNotIn("tells:", run("--text", "add a robust cache")[1])

    def test_staged_density_counts_added_lines_only(self):
        with tempfile.TemporaryDirectory() as repo:
            git(repo, "init", "-q")
            path = os.path.join(repo, "a.md")
            with open(path, "w", encoding="utf-8", newline="\n") as file:
                file.write("A robust and seamless intro line.\n")
            git(repo, "add", "a.md")
            git(repo, "commit", "-qm", "x")
            with open(path, "a", encoding="utf-8", newline="\n") as file:
                file.write("\nThe build caches the restore step. This keeps the build fast.\n")
            git(repo, "add", "a.md")

            _, out = run("--staged", cwd=repo)

            self.assertIn("a.md:3: check: closing restatement", out)
            self.assertIn("a.md: tells: 1 in 11 words", out)
            self.assertNotIn("a.md:1:", out)

    def test_staged_paragraph_checks_skip_committed_lines(self):
        with tempfile.TemporaryDirectory() as repo:
            git(repo, "init", "-q")
            path = os.path.join(repo, "a.md")
            with open(path, "w", encoding="utf-8", newline="\n") as file:
                file.write("The build caches the restore step. This keeps the build fast.\n")
            git(repo, "add", "a.md")
            git(repo, "commit", "-qm", "x")
            with open(path, "a", encoding="utf-8", newline="\n") as file:
                file.write("\nA clean build takes 4 minutes.\n")
            git(repo, "add", "a.md")

            _, out = run("--staged", cwd=repo)

            self.assertNotIn("closing restatement", out)


class Fences(unittest.TestCase):
    def test_inner_fence_does_not_end_outer_code_fence(self):
        draft = "````text\n```rust\nlet a = 1; // name the thing\n```\nthe walk lands — here\n````\n"
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as file:
            file.write(draft)
        try:
            self.assertEqual(run(file.name, knobs=NO_DASHES), (0, "0 hard, 0 to check\n"))
        finally:
            os.unlink(file.name)

    def test_draft_wrapper_fence_is_checked_as_prose(self):
        draft = "````\nthe walk lands — here\n```rust\nlet a = 1; // name it\n```\n````\n"
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as file:
            file.write(draft)
        try:
            code, out = run(file.name, knobs=NO_DASHES)
            self.assertEqual(code, 1)
            self.assertIn(":2: hard: em or en dash", out)
            self.assertNotIn(":4:", out)
        finally:
            os.unlink(file.name)

    def test_markdown_wrapper_fence_is_checked_as_prose(self):
        for info in ("markdown", "md"):
            with self.subTest(info=info):
                code, out = run_file(f"````{info}\nthe scan — then\n```rust\nlet a = 1; // b -- c\n```\n````\n",
                                     knobs=NO_DASHES)
                self.assertEqual(code, 1)
                self.assertIn(":2: hard: em or en dash", out)
                self.assertNotIn(":4:", out)

    def test_staged_line_inside_existing_fence_is_skipped(self):
        with tempfile.TemporaryDirectory() as repo:
            git(repo, "init", "-q")
            path = os.path.join(repo, "a.md")
            with open(path, "w", encoding="utf-8", newline="\n") as file:
                file.write("# a\n\n```\ncode one\n```\n")
            git(repo, "add", "a.md")
            git(repo, "commit", "-qm", "x")
            with open(path, "w", encoding="utf-8", newline="\n") as file:
                file.write("# a\n\n```\ncode one\ncode two -- added\n```\nthe scan — then\n")
            git(repo, "add", "a.md")

            code, out = run("--staged", cwd=repo, knobs=NO_DASHES)

            self.assertEqual(code, 1)
            self.assertNotIn("a.md:5:", out)
            self.assertIn("a.md:7: hard: em or en dash", out)


class StagedPaths(unittest.TestCase):
    def test_path_with_a_space_and_non_ascii_characters_is_checked(self):
        with tempfile.TemporaryDirectory() as repo:
            git(repo, "init", "-q")
            name = "my notes ü.md"
            with open(os.path.join(repo, name), "w", encoding="utf-8", newline="\n") as file:
                file.write("the scan — then\n")
            git(repo, "add", name)

            code, out = run("--staged", cwd=repo, knobs=NO_DASHES)

            self.assertEqual(code, 1)
            self.assertIn(f"{name}:1: hard: em or en dash", out)


def env_with(**values):
    env = dict(os.environ)
    env.pop("VALE", None)
    env.update(values)
    return env


MISSING_VALE = os.path.join(tempfile.gettempdir(), "no-such-folder", "vale")


# Writes a stand-in for Vale that prints `output` and exits with `code`.
def broken_vale(folder, output, code):
    if sys.platform == "win32":
        path = os.path.join(folder, "vale.bat")
        script = f"@echo {output}\n@exit /b {code}\n"
    else:
        path = os.path.join(folder, "vale")
        script = f"#!/bin/sh\necho '{output}'\nexit {code}\n"
    with open(path, "w", encoding="utf-8", newline="\n") as file:
        file.write(script)
    os.chmod(path, os.stat(path).st_mode | stat.S_IEXEC)
    return path


class ValeCall(unittest.TestCase):
    """Runs the script with a broken Vale, so these tests don't need Vale. A run without Vale's rules would pass as
    clean, so a Vale that fails stops the script like a missing one."""

    def assert_fails_for_broken_vale(self, result, reason):
        self.assertEqual(result.returncode, 2)
        self.assertIn("<text>:1: hard: em or en dash", result.stdout)
        self.assertNotRegex(result.stdout, r"\d+ hard, \d+ to check")
        self.assertEqual(len(result.stderr.splitlines()), 1, result.stderr)
        self.assertTrue(result.stderr.startswith(f"vale failed: {reason}"), result.stderr)

    def test_vale_that_does_not_start_stops_the_run(self):
        with tempfile.TemporaryDirectory() as folder:
            fake = os.path.join(folder, "vale.exe")
            with open(fake, "w", encoding="utf-8") as file:
                file.write("not a program\n")
            result = run_process("--text", "the scan — then", env=env_with(VALE=fake), knobs=NO_DASHES)

        self.assert_fails_for_broken_vale(result, "")

    def test_vale_that_exits_with_an_error_stops_the_run(self):
        with tempfile.TemporaryDirectory() as folder:
            vale = broken_vale(folder, "E100 bad config", 3)
            result = run_process("--text", "the scan — then", env=env_with(VALE=vale), knobs=NO_DASHES)

        self.assert_fails_for_broken_vale(result, "E100 bad config")

    def test_vale_output_that_isnt_json_stops_the_run(self):
        with tempfile.TemporaryDirectory() as folder:
            vale = broken_vale(folder, "not json", 0)
            result = run_process("--text", "the scan — then", env=env_with(VALE=vale), knobs=NO_DASHES)

        self.assert_fails_for_broken_vale(result, "not json")

    def test_vale_that_times_out_stops_the_run(self):
        module = load_script()

        def fake(args, **options):
            if args[0] == "git":
                raise FileNotFoundError(args[0])
            raise subprocess.TimeoutExpired(args, options["timeout"])

        # The script sets the encoding of its streams, which needs a TextIOWrapper.
        out, err = (io.TextIOWrapper(io.BytesIO(), encoding="utf-8") for _ in range(2))
        with tempfile.TemporaryDirectory() as folder:
            vale = broken_vale(folder, "{}", 0)
            write_knobs(folder, NO_DASHES)
            with mock.patch.dict(os.environ, VALE=vale, CLAUDE_PLUGIN_DATA=folder, LOTER_DATA=""), \
                    mock.patch.object(module.subprocess, "run", fake), \
                    mock.patch("sys.stdout", out), mock.patch("sys.stderr", err):
                code = module.main(["--text", "the scan — then"])

        out.flush()
        err.flush()
        result = subprocess.CompletedProcess([], code, out.buffer.getvalue().decode(), err.buffer.getvalue().decode())
        self.assert_fails_for_broken_vale(result, f"timed out after {module.VALE_TIMEOUT} seconds")


class NothingToCheck(unittest.TestCase):
    # A commit with only deletions stages no text, so no rule has anything to read.
    def test_staged_without_text_passes_before_looking_for_vale(self):
        with tempfile.TemporaryDirectory() as repo:
            git(repo, "init", "-q")
            result = run_process("--staged", cwd=repo, env=env_with(VALE=MISSING_VALE))

        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, "0 hard, 0 to check\n", ""))


class MissingVale(unittest.TestCase):
    """Runs the script without Vale. A run without Vale's rules would pass as clean, so the script fails instead."""

    def assert_fails_for_missing_vale(self, result, reason):
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stderr, reason + "\n")
        self.assertNotRegex(result.stdout, r"\d+ hard, \d+ to check")
        self.assertNotIn("tells:", result.stdout)

    def test_vale_path_that_is_missing_is_named(self):
        result = run_process("--text", "it walks the tree", env=env_with(VALE=MISSING_VALE))

        self.assert_fails_for_missing_vale(result, f"vale not found: VALE points at a missing file, {MISSING_VALE}")

    def test_vale_missing_from_path_prints_where_it_looked_and_the_install_command(self):
        with tempfile.TemporaryDirectory() as empty:
            result = run_process("--text", "it walks the tree", env=env_with(PATH=empty))

        hint = load_script().install_hint()
        self.assert_fails_for_missing_vale(result, f"vale not found on PATH and VALE isn't set, install it with {hint}")

    def test_every_mode_fails_without_vale(self):
        env = env_with(VALE=MISSING_VALE)
        reason = f"vale not found: VALE points at a missing file, {MISSING_VALE}"
        with tempfile.TemporaryDirectory() as repo:
            git(repo, "init", "-q")
            path = os.path.join(repo, "a.md")
            with open(path, "w", encoding="utf-8", newline="\n") as file:
                file.write("It reads the config.\n")
            git(repo, "add", "a.md")
            runs = {
                "--text": run_process("--text", "add tick provider", env=env),
                "--staged": run_process("--staged", cwd=repo, env=env),
                "file": run_process(path, env=env),
                "stdin": run_process(stdin="It reads the config.\n", env=env),
            }
        for mode, result in runs.items():
            with self.subTest(mode=mode):
                self.assert_fails_for_missing_vale(result, reason)

    # The commit guard reads the hard findings from the output, so they still print before the script stops.
    def test_hard_findings_still_print_without_vale(self):
        result = run_process("--text", "the scan — then", env=env_with(VALE=MISSING_VALE), knobs=NO_DASHES)

        self.assertEqual(result.returncode, 2)
        self.assertIn("<text>:1: hard: em or en dash", result.stdout)


def completed(stdout, code=0):
    return subprocess.CompletedProcess([], code, stdout=stdout, stderr="")


class ValeOutput(unittest.TestCase):
    """Feeds made-up Vale results to check_vale, so these tests don't need Vale."""

    def check(self, fake):
        module = load_script()
        findings = []
        text = module.Text("draft.md", [(1, "It reads `the code` and stops."), (2, "")])
        with mock.patch.object(module.subprocess, "run", fake):
            note = module.check_vale("vale", [text], findings)
        return note, findings

    def alert(self, match):
        return json.dumps({"0.md": [{"Line": 1, "Check": "Tells.Walk", "Message": "Fix it.", "Match": match}]})

    def test_timeout_prints_a_note_and_removes_the_folder(self):
        folders = []

        def fake(args, **options):
            folders.append(options["cwd"])
            raise subprocess.TimeoutExpired(args, options["timeout"])

        note, findings = self.check(fake)
        self.assertTrue(note.startswith("vale failed: "), note)
        self.assertIn("timed out", note)
        self.assertEqual(findings, [])
        self.assertFalse(os.path.exists(folders[0]))

    def test_error_prints_the_text_field_of_vale(self):
        error = json.dumps({"Line": 1, "Text": "The StylesPath 'x' doesn't exist.", "Code": "E201"}, indent=2)
        note, _ = self.check(lambda args, **options: completed(error, 2))
        self.assertEqual(note, "vale failed: The StylesPath 'x' doesn't exist.")

    def test_error_without_json_prints_its_first_line_that_is_not_a_brace(self):
        note, _ = self.check(lambda args, **options: completed("{\nbroken here\n", 2))
        self.assertEqual(note, "vale failed: broken here")

    def test_match_over_2_lines_prints_on_1_line(self):
        _, findings = self.check(lambda args, **options: completed(self.alert("walks\n  the")))
        self.assertEqual(findings, [("draft.md", 1, "check", "Tells.Walk", "Fix it. (walks the)")])

    def test_masked_code_span_prints_the_line(self):
        _, findings = self.check(lambda args, **options: completed(self.alert("reads ******** and")))
        self.assertEqual(findings[0][4], "Fix it. (It reads `the code` and stops.)")

    def test_vale_reads_the_folder_not_each_file(self):
        calls = []

        def fake(args, **options):
            calls.append(args)
            return completed("{}")

        self.check(fake)
        self.assertEqual(calls[0][-1], ".")


if __name__ == "__main__":
    unittest.main()
