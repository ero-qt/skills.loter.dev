"""Tests for the Vale rules in skills/repo-writing/vale, run through prose_check.py with `python3 -m unittest`.

They need Vale on PATH or at the path in the VALE environment variable. Without it they're skipped, except in CI.
"""

import glob
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.join(os.path.dirname(__file__), "..")
SCRIPT = os.path.join(ROOT, "skills", "repo-writing", "scripts", "prose_check.py")
RULES = os.path.join(ROOT, "skills", "repo-writing", "vale", "styles", "Tells")
VALE = os.environ.get("VALE") or shutil.which("vale")
MISSING = "Vale isn't installed. Put it on PATH or set VALE to its path to run these tests."

# Each rule gets sentences it must flag and the fixed sentences it must not flag. A fixed sentence must not get
# any check finding at all.
CASES = {
    "Tells.FileSubject": (
        ["`install.md` has the commands.", "`deps.txt` lists every package we pin.",
         "`notes.md` contains the licenses.", "`design.md` describes the format."],
        ["The commands are in `install.md`.", "Every package we pin is in `deps.txt`.", "`config.toml` has to exist.",
         "`config.toml` has a `[server]` section."],
    ),
    "Tells.NegationSubject": (
        ["No worker writes to the log.", "Nothing in the cache expires.", "Neither script reads the token."],
        ["The workers don't write to the log.", "No more than 4 workers run at once.", "No trailers of any kind.",
         "No idea why it fails on Mac.", "No breaking changes.", "No one has reported this on Linux yet.",
         "No changes are needed on your side.", "Nothing changed in the public API."],
    ),
    "Tells.ClippedNegation": (
        ["The plugin needs no setup.", "The dry run prints nothing.", "It's a helper that nothing calls."],
        ["The plugin doesn't need any setup.", "The dry run doesn't print anything.",
         "It's a helper that isn't called anywhere.", "I got nothing back from the server.",
         "I left no stone unturned."],
    ),
    "Tells.VerbAsNoun": (
        ["It waits for the index's load.", "The tool starts the archive's read on its own."],
        ["It waits until the index is loaded.", "The tool reads the archive on its own.",
         "It logs the job's start time.", "It logs the user's read speed.", "The parser's run loop is slow.",
         "It waits for the page's load event.", "It jumps to the program's start address.",
         "The table's read lock is taken."],
    ),
    "Tells.ActionNoun": (
        ["A fetch that times out gets 1 more try.", "A parse which fails keeps the old config."],
        ["When fetching times out, it tries 1 more time.", "If parsing fails, the old config stays."],
    ),
    "Tells.BuildActor": (
        ["The build writes the binaries to `out`.", "The install needs Python 3.12."],
        ["Building writes the binaries to `out`.", "Installing needs Python 3.12.", "The build takes 4 minutes."],
    ),
    "Tells.CommaAndClause": (
        ["The parser reads the header, and the writer ignores it.",
         "The cache fills on start, and every request hits it."],
        ["The parser reads the header because the writer ignores it.", "It copies the config, the cache, and the log.",
         "It runs on Linux, Mac, and Windows.", "We tested the parser, the writer, and the old importer."],
    ),
    "Tells.SoTail": (
        ["It keeps the index in memory, so lookups are instant.", "We cache the token, so logins feel quick.",
         "Caches the index, so every search is fast.", "Runs the job nightly, so every change gets tested."],
        ["It keeps the index in memory. Without it, every lookup reads all 9,000 files again.",
         "We cache the token, so a second login within an hour doesn't ask for the password.",
         "The token expired, so I had to log in again.", "The file was missing, so the build failed.",
         "CI was red, so I rebased.", "The port is fixed, so you can hardcode it.",
         "It's only a draft, so feel free to push to it."],
    ),
    "Tells.AdverbPosition": (
        ["The importer supports only PNG.", "The job runs on tags only.", "It reads also the footer."],
        ["The importer only supports PNG.", "The job only runs on tags.", "It also reads the footer.",
         "The tests also pass on Mac.", "It works only if the cache is warm.", "It was used only once."],
    ),
    "Tells.ThingPossessive": (
        ["Sort it in the table's order.", "Take the list's last item."],
        ["Sort it in the order of the table.", "Take the last item of the list.", "A file's owner can delete it."],
    ),
    "Tells.ThingSpeaks": (
        ["The server refuses the upload.", "The manifest claims 3 entries.", "Refuses the upload when it's too big.",
         "The docs claim it works on Mac.", "Servers refuse the upload.", "The log claims that the job passed."],
        ["The upload fails with a 413 status.", "The manifest lists 3 entries.", "Pick the tone to use.",
         "The worker claims a job from the queue.", "GitHub claims the token is invalid.", "The name is the claim.",
         "Each claim in the list needs a source.", "I checked their claims against the log."],
    ),
    "Tells.Walk": (
        ["It walks the dependency tree.", "A walk over the entries finds the key."],
        ["It goes through the dependency tree.", "Going through the entries finds the key.",
         "The walkthrough video is 4 minutes long.", "I walked through the code with her.",
         "Let me walk you through it."],
    ),
    "Tells.Gives": (
        ["The lookup gives a list of paths.", "Print what the parser gives back.", "The calls give a list."],
        ["The lookup returns a list of paths.", "Print what the parser returns.", "I gave the new flag a try.",
         "It gives up after 3 tries.", "That gives me an idea.", "This gives you a faster build.",
         "This PR gives users a way to cancel."],
    ),
    "Tells.CatchAllHeading": (
        ["### Other changes", "### Misc", "### Misc.", "### Other improvements", "### Miscellaneous fixes",
         "### Various fixes", "### General"],
        ["### Changed defaults", "### Windows support", "### Other platforms"],
    ),
    "Tells.BlockLeadIn": (
        ["The command below installs the hooks.", "The config file looks like this:", "Run the following command:",
         "Here is the command:", "Here's an example:", "The following table lists the flags."],
        ["Install the hooks with `make hooks`.", "The checks run in the order listed below.",
         "The list above is sorted by name.", "It looks like this on Windows."],
    ),
    "Tells.TypeApposition": (
        ["It adds a `Retry` type.", "I wrote the `Cache` class for it."],
        ["It adds `Retry`.", "I wrote `Cache` for it.", "A `Vec<u8>` type alias would help.",
         "The `Foo` trait object is boxed."],
    ),
}

# The control line is flagged in every run, so a test that checks for a missing finding can't pass on a failed run.
CONTROL = "It walks the dependency tree."
CONTROL_RULE = "Tells.Walk"

# Findings about the whole text, which don't belong to the line they print on.
WHOLE_TEXT = ("same verb in many sentences",)


def run(*args, stdin=None, cwd=None, env=None):
    # An empty data folder and a folder outside a repo keep the machine's knobs out.
    env = dict(env or os.environ, CLAUDE_PLUGIN_DATA="", LOTER_DATA="")
    result = subprocess.run([sys.executable, "-I", SCRIPT, *args], input=stdin, capture_output=True,
                            cwd=cwd or tempfile.gettempdir(), env=env, encoding="utf-8")
    return result.returncode, result.stdout


def git(cwd, *args):
    # Sets an identity because CI runners don't have a git user configured.
    subprocess.run(["git", "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false", "-c", "user.name=test",
                    "-c", "user.email=test@example.com", *args],
                   cwd=cwd, check=True, capture_output=True)


def write(folder, name, text):
    path = os.path.join(folder, name)
    with open(path, "w", encoding="utf-8", newline="\n") as file:
        file.write(text)
    return path


class Install(unittest.TestCase):
    def test_vale_is_installed_in_ci(self):
        if not os.environ.get("CI"):
            self.skipTest("only checked in CI")
        self.assertIsNotNone(VALE, MISSING)


@unittest.skipUnless(VALE, MISSING)
class Rules(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Runs every sentence in 1 call, each as its own paragraph, and keeps the findings of each line.
        cls.lines = {}
        text = []
        for rule, (flagged, clean) in CASES.items():
            for sentence in flagged + clean:
                cls.lines[(rule, sentence)] = len(text) + 1
                text += [sentence, ""]
        _, cls.out = run(stdin="\n".join(text))

    def line_findings(self, rule, sentence):
        prefix = f"<stdin>:{self.lines[(rule, sentence)]}: check: "
        found = [line[len(prefix):] for line in self.out.splitlines() if line.startswith(prefix)]
        return [finding for finding in found if not finding.startswith(WHOLE_TEXT)]

    def test_each_rule_flags_its_tell(self):
        for rule, (flagged, _) in CASES.items():
            for sentence in flagged:
                with self.subTest(rule=rule, sentence=sentence):
                    self.assertTrue(any(finding.startswith(f"{rule}:") for finding in self.line_findings(rule, sentence)),
                                    self.line_findings(rule, sentence))

    def test_each_fixed_sentence_gets_no_check_finding(self):
        self.assertTrue(self.line_findings("Tells.Walk", CONTROL))
        for rule, (_, clean) in CASES.items():
            for sentence in clean:
                with self.subTest(rule=rule, sentence=sentence):
                    self.assertEqual(self.line_findings(rule, sentence), [])

    def test_every_rule_file_has_cases(self):
        names = {"Tells." + os.path.basename(path)[:-4] for path in glob.glob(os.path.join(RULES, "*.yml"))}
        self.assertEqual(names, set(CASES))
        for rule, (flagged, clean) in CASES.items():
            with self.subTest(rule=rule):
                self.assertGreaterEqual(len(flagged), 2)
                self.assertGreaterEqual(len(clean), 2)

    def test_code_spans_and_blocks_are_skipped(self):
        _, out = run(stdin=f"Rename `walk_tree` to something.\n\n```\nit walks the tree\n```\n\n{CONTROL}\n")
        self.assertIn(f"<stdin>:7: check: {CONTROL_RULE}:", out)
        self.assertNotIn("<stdin>:1: check: Tells.Walk", out)
        self.assertNotIn("<stdin>:4: check: Tells.Walk", out)

    def test_text_argument_is_checked(self):
        self.assertIn("<text>:1: check: Tells.Walk:", run("--text", "it walks the tree")[1])

    def test_vale_findings_count_toward_the_density_line(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertIn("tells: 1 in 5 words", run(write(folder, "draft.md", f"{CONTROL}\n"))[1])

    def test_skill_and_tells_files_skip_vale(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertIn(f"check: {CONTROL_RULE}", run(write(folder, "draft.md", f"{CONTROL}\n"))[1])
            self.assertNotIn("Tells.Walk", run(write(folder, "tells.md", f"{CONTROL}\n"))[1])

    def test_rule_of_the_script_wins_over_its_twin(self):
        text = (f"The reader checks the cache, and the writer skips it.\n\nThe parser says no and claims the file is "
                f"broken.\n\n{CONTROL}\n")
        _, out = run(stdin=text)
        self.assertIn(f"<stdin>:5: check: {CONTROL_RULE}:", out)
        self.assertIn("<stdin>:1: check: clause after ', and'", out)
        self.assertNotIn("<stdin>:1: check: Tells.CommaAndClause", out)
        self.assertIn("<stdin>:3: check: 'says' for code or output", out)
        self.assertNotIn("<stdin>:3: check: Tells.ThingSpeaks", out)

    def test_staged_lines_keep_their_line_numbers(self):
        with tempfile.TemporaryDirectory() as repo:
            git(repo, "init", "-q")
            path = write(repo, "a.md", "# Notes\n\nIt walks the old tree.\n")
            git(repo, "add", "a.md")
            git(repo, "commit", "-qm", "x")
            with open(path, "a", encoding="utf-8", newline="\n") as file:
                file.write("\n```\nit walks the code\n```\n\nIt walks the new tree.\n\n    It walks the indented tree.\n")
            write(repo, "b.py", "x = 1\n# goes through the list and walks each entry\n")
            git(repo, "add", "a.md", "b.py")

            _, out = run("--staged", cwd=repo)

            self.assertIn("a.md:9: check: Tells.Walk:", out)
            self.assertIn("a.md:11: check: Tells.Walk:", out)
            self.assertIn("b.py:2: check: Tells.Walk:", out)
            self.assertNotIn("a.md:3:", out)
            self.assertNotIn("a.md:6:", out)

    def test_findings_print_on_1_line_each(self):
        _, out = run(stdin="The parser reads the header,\nand the writer ignores it.\n")
        for line in out.splitlines():
            with self.subTest(line=line):
                self.assertRegex(line, r"^(<stdin>:\d+: (check|hard): |<stdin>: tells: |\d+ hard, )")


class Explain(unittest.TestCase):
    def test_explain_prints_the_row_of_a_vale_rule(self):
        code, out = run("--explain", "Tells.FileSubject")
        self.assertEqual(code, 0)
        self.assertIn("Tell: A file as the subject", out)


if __name__ == "__main__":
    unittest.main()
