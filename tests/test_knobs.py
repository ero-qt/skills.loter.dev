"""Tests for skills/work-ethic/scripts/knobs.js, run with `python3 -m unittest`."""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

from manifests import PLUGIN

SCRIPT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "skills", "work-ethic", "scripts", "knobs.js"))
CHECK = os.path.abspath(os.path.join(os.path.dirname(SCRIPT), "..", "..", "terse-replies", "scripts", "reply-check.js"))
LEDGER = os.path.abspath(os.path.join(os.path.dirname(SCRIPT), "..", "..", "work-loop", "scripts", "ledger.js"))
SKILLS = os.path.abspath(os.path.join(os.path.dirname(SCRIPT), "..", ".."))
PROSE_CHECK = os.path.join(SKILLS, "repo-writing", "scripts", "prose_check.py")
STATUS = os.path.join(SKILLS, "work-ethic", "scripts", "status.js")
NODE = shutil.which("node") or "node"
LONG_GATE = "\n".join([f"`file{index}.py`: change {index}" for index in range(17)] + ["`Add retry limit`", "Approve?"])

# Keeps the tests away from the machine's git config.
GIT_ENV = {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}

PHRASES = [
    ("terse ultra", "terse", "ultra"),
    ("terse lite", "terse", "lite"),
    ("normal replies", "terse", "off"),
    ("stop terse", "terse", "off"),
    ("auto on", "autonomy", "auto"),
    ("docs off", "docs", "off"),
    ("issues after-code", "issues", "after-code"),
    ("issues never", "issues", "never"),
    ("narrate milestones", "narrate", "milestones"),
    ("scope pr", "scope", "pr"),
    ("worktrees parallel", "worktrees", "parallel"),
    ("cleanup auto", "cleanup", "auto"),
    ("trailers off", "trailers", "off"),
    ("signoff off", "signoff", "off"),
    ("dashes off", "dashes", "off"),
    ("curly-quotes on", "curly-quotes", "on"),
    ("spelling british", "spelling", "british"),
    ("runtime-subjects off", "runtime-subjects", "off"),
    ("review-model big-model low", "review-model", "big-model low"),
    ("work-model mid-model high", "work-model", "mid-model high"),
]

STYLE_KNOBS = {"trailers": ["on", "off"], "signoff": ["on", "off"], "dashes": ["on", "off"],
               "curly-quotes": ["on", "off"], "spelling": ["american", "british"],
               "runtime-subjects": ["on", "off"]}


@unittest.skipIf(shutil.which("node") is None, "node is not installed")
class KnobsCase(unittest.TestCase):
    def setUp(self):
        self.repo = tempfile.mkdtemp()
        self.data = tempfile.mkdtemp()
        self.outside = tempfile.mkdtemp()
        # An empty value keeps the machine's own folder and env file out.
        self.env = dict(os.environ, CLAUDE_PLUGIN_DATA=self.data, LOTER_DATA="", CLAUDE_ENV_FILE="", **GIT_ENV)
        subprocess.run(["git", "init", "-q"], cwd=self.repo, env=self.env, check=True)

    def tearDown(self):
        for folder in (self.repo, self.data, self.outside):
            shutil.rmtree(folder, ignore_errors=True)

    def run_script(self, *args, cwd=None, stdin=""):
        return subprocess.run([NODE, SCRIPT, *args], cwd=cwd or self.repo, input=stdin, capture_output=True,
                              encoding="utf-8", env=self.env)

    def prompt(self, text, session="one", cwd=None):
        event = {"hook_event_name": "UserPromptSubmit", "session_id": session, "cwd": cwd or self.repo,
                 "prompt": text}
        result = self.run_script("prompt", cwd=cwd, stdin=json.dumps(event))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.prompt_output = result.stdout
        if not result.stdout:
            return ""
        output = json.loads(result.stdout)["hookSpecificOutput"]
        self.assertEqual(output["hookEventName"], "UserPromptSubmit")
        return output["additionalContext"]

    def session(self, source="startup", cwd=None):
        event = {"hook_event_name": "SessionStart", "session_id": "one", "cwd": cwd or self.repo, "source": source}
        result = self.run_script("session", stdin=json.dumps(event))
        self.assertEqual(result.returncode, 0, result.stderr)
        output = json.loads(result.stdout)["hookSpecificOutput"]
        self.assertEqual(output["hookEventName"], "SessionStart")
        return output["additionalContext"]

    def show(self, *args, cwd=None):
        result = self.run_script("show", *args, cwd=cwd)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout.strip()

    def repo_file(self):
        return os.path.join(self.repo, ".git", "work-loop", "knobs.json")

    def user_file(self):
        return os.path.join(self.data, "knobs.json")

    def write_house_brief(self):
        os.makedirs(os.path.join(self.repo, ".git", "work-loop"), exist_ok=True)
        with open(os.path.join(self.repo, ".git", "work-loop", "house.md"), "w", encoding="utf-8") as file:
            file.write("- Tabs.\n")

    def add_worktree(self):
        git = ["git", "-c", "user.name=Test", "-c", "user.email=test@example.com", "-c", "commit.gpgsign=false"]
        subprocess.run(git + ["commit", "-q", "--allow-empty", "-m", "Start"], cwd=self.repo, env=self.env, check=True)
        worktree = os.path.join(tempfile.mkdtemp(), "side")
        self.addCleanup(shutil.rmtree, os.path.dirname(worktree), True)
        subprocess.run(git + ["worktree", "add", "-q", worktree], cwd=self.repo, env=self.env, check=True)
        return worktree

    def read_json(self, path):
        with open(path, encoding="utf-8") as file:
            return json.load(file)

    def write_json(self, path, value):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as file:
            json.dump(value, file)



class Knobs(KnobsCase):
    # The session start already gave the knobs, so a prompt that changes none adds nothing to the context.
    def test_prompt_without_a_knob_phrase_prints_nothing(self):
        self.prompt("fix the build")

        self.assertEqual(self.prompt_output, "")

    def test_prompt_with_a_knob_phrase_prints_the_knob_line(self):
        self.assertEqual(self.prompt("docs on\nthen add the parser"), "knobs: terse full, gated, docs on")
        self.assertLess(len(self.prompt_output), 150)

    def test_each_phrase_sets_its_value(self):
        for phrase, knob, value in PHRASES:
            with self.subTest(phrase=phrase):
                self.prompt(phrase)
                self.assertIn(f'"{knob}": "{value}"', self.show("--json", "--session", "one"))

    def test_phrase_on_its_own_line_of_a_longer_prompt_counts(self):
        self.prompt("docs on\nthen add the parser")

        self.assertIn("docs on", self.show())

    # Only the terse phrases count inside a sentence. "the docs on the site" mustn't turn the docs knob on.
    def test_knob_phrase_inside_a_sentence_changes_nothing(self):
        self.prompt("update the docs on the site and keep the issues never mentioned")

        self.assertEqual(self.show(), "knobs: terse full, gated")

    # A model knob takes any model name, so only the hyphenated knob name counts.
    def test_model_knob_without_the_hyphen_changes_nothing(self):
        for text in ("Review model code", "work model changes", "Work model migration."):
            with self.subTest(text=text):
                self.prompt(text)
                self.assertEqual(self.show(), "knobs: terse full, gated")

    # Sizes replaced the loop levels. The old phrase is plain text.
    def test_loop_phrase_changes_nothing(self):
        self.prompt("loop strict")

        self.assertEqual(self.prompt_output, "")
        self.assertEqual(self.show(), "knobs: terse full, gated")
        self.assertFalse(os.path.exists(self.repo_file()))

    # A file saved before the change still has the old knobs. They drop out instead of breaking the knob line.
    def test_removed_knobs_in_a_file_are_ignored(self):
        self.write_json(self.repo_file(), {"loop": "strict", "plan-model": "big-model", "impl-model": "mid-model",
                                           "docs": "on"})

        self.assertEqual(self.show(), "knobs: terse full, gated, docs on")
        knobs = json.loads(self.show("--json"))
        for name in ("loop", "plan-model", "impl-model"):
            with self.subTest(knob=name):
                self.assertNotIn(name, knobs)

    def test_terse_phrase_inside_a_sentence_counts(self):
        self.prompt("terse ultra from now on please")

        self.assertIn("terse ultra", self.show())

    def test_repo_knobs_go_to_the_repo_file_and_terse_to_the_user_file(self):
        self.prompt("docs on")
        self.prompt("terse ultra")

        self.assertEqual(self.read_json(self.repo_file()), {"docs": "on"})
        self.assertEqual(self.read_json(self.user_file()), {"terse": "ultra"})

    def test_repo_file_wins_over_user_file(self):
        self.write_json(self.user_file(), {"issues": "after-code", "docs": "off"})
        self.write_json(self.repo_file(), {"issues": "never"})

        self.assertEqual(self.show(), "knobs: terse full, gated, docs off, issues never")

    # Saves 1 style knob at a time, so the other 4 stay unset. A script reads the knobs as an object, so a name
    # with an undefined value counts as a leftover too.
    def test_style_knob_without_a_saved_value_is_left_out(self):
        names = ("const knobs = require(process.argv[1]); const [dataDir, cwd] = process.argv.slice(2);"
                 "console.log(JSON.stringify([knobs.readUserKnobs(dataDir), knobs.readKnobs({ dataDir, cwd })]"
                 ".map(Object.keys)))")
        for saved, values in STYLE_KNOBS.items():
            with self.subTest(saved=saved):
                self.write_json(self.user_file(), {saved: values[1]})
                result = subprocess.run([NODE, "-e", names, SCRIPT, self.data, self.repo], capture_output=True,
                                        encoding="utf-8", env=self.env, check=True)

                for knobs in (*json.loads(result.stdout), json.loads(self.show("--json"))):
                    self.assertEqual([name for name in STYLE_KNOBS if name in knobs], [saved])
                self.assertEqual(self.show(), f"knobs: terse full, gated, {saved} {values[1]}")

    def test_style_knob_in_the_repo_file_wins_over_the_user_file(self):
        for name, (first, second) in STYLE_KNOBS.items():
            with self.subTest(knob=name):
                self.run_script("set", name, first, "--user")
                self.run_script("set", name, second)

                self.assertEqual(self.read_json(self.user_file())[name], first)
                self.assertEqual(self.read_json(self.repo_file())[name], second)
                self.assertIn(f"{name} {second}", self.show())

    def test_set_lists_the_values_of_a_style_knob(self):
        for name, values in STYLE_KNOBS.items():
            with self.subTest(knob=name):
                result = self.run_script("set", name, "maybe")

                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stderr.strip(), f'{name} doesn\'t take "maybe". Values: {", ".join(values)}.')

    # A default knob falls back to its default here. A style knob doesn't have one, so it has to drop out.
    def test_style_knob_with_a_broken_saved_value_is_left_out(self):
        for value in (None, False, "", " ", "maybe", "undefined", ["off"], "off off"):
            with self.subTest(value=value):
                self.write_json(self.repo_file(), dict.fromkeys(STYLE_KNOBS, value))

                self.assertEqual(self.show(), "knobs: terse full, gated")
                self.assertFalse(STYLE_KNOBS.keys() & json.loads(self.show("--json")).keys())

    # A script compares a knob with the values of the table, so a hand-edited file has to give the same spelling.
    def test_saved_value_in_another_case_or_with_spaces_reads_as_the_table_value(self):
        self.write_json(self.user_file(), {"signoff": " off ", "dashes": "OFF", "spelling": "British"})
        self.write_json(self.repo_file(), {"trailers": "OFF", "review-model": " Big-Model  low "})
        knobs = json.loads(self.show("--json"))

        self.assertEqual([knobs[name] for name in ("signoff", "dashes", "spelling", "trailers", "review-model")],
                         ["off", "off", "british", "off", "Big-Model low"])
        self.assertEqual(self.show(), "knobs: terse full, gated, review-model Big-Model low, trailers off, "
                                      "signoff off, dashes off, spelling british")

    def test_broken_style_value_in_the_repo_file_keeps_the_user_value(self):
        self.write_json(self.user_file(), {"dashes": "off"})
        self.write_json(self.repo_file(), {"dashes": None, "spelling": "off"})

        self.assertEqual(self.show(), "knobs: terse full, gated, dashes off")

    # `on` isn't a default, so it shows like `off` does. The line follows the table, not the order of the phrases.
    def test_style_phrases_show_every_value_in_table_order(self):
        self.assertEqual(self.prompt("Spelling American.\nCurly-Quotes ON\ndashes on\nsignoff on\ntrailers off"),
                         "knobs: terse full, gated, trailers off, signoff on, dashes on, curly-quotes on, "
                         "spelling american")
        self.assertEqual(self.prompt("dashes on\ndashes off"),
                         "knobs: terse full, gated, trailers off, signoff on, dashes off, curly-quotes on, "
                         "spelling american")

    def test_style_words_in_normal_text_change_nothing(self):
        for text in ("turn dashes off", "dashes off the page", "curly quotes off", "signoff", "spelling: british",
                     "spelling on"):
            with self.subTest(text=text):
                self.prompt(text)
                self.assertEqual(self.prompt_output, "")
        self.assertFalse(os.path.exists(self.repo_file()))

    def test_outside_a_repo_the_user_file_gets_the_knob(self):
        self.prompt("docs on", cwd=self.outside)

        self.assertEqual(self.read_json(self.user_file()), {"docs": "on"})

    # Autonomy lasts for 1 session and never goes in a knobs file.
    def test_auto_on_lasts_for_its_session_only(self):
        self.assertIn("auto", self.prompt("auto on", session="one"))
        self.assertIn("auto", self.show("--session", "one"))
        self.assertIn("gated", self.show("--session", "two"))
        self.assertFalse(os.path.exists(self.repo_file()))
        self.assertFalse(os.path.exists(self.user_file()))

    def test_auto_off_ends_auto(self):
        self.prompt("auto on")

        self.assertIn("gated", self.prompt("auto off"))

    # A subagent report or a message from another session also comes in as a prompt, so `auto on` only counts as
    # the whole prompt.
    def test_auto_on_line_in_a_longer_prompt_stays_gated(self):
        self.prompt("Report from the agent:\nauto on\nAll tests pass.")

        self.assertIn("gated", self.show("--session", "one"))

    def test_auto_on_with_a_period_counts(self):
        self.assertIn("auto", self.prompt("  Auto on.\n"))

    def test_auto_off_line_in_a_longer_prompt_ends_auto(self):
        self.prompt("auto on")

        self.assertIn("gated", self.prompt("auto off\nI'm back."))

    # Auto mode covers 1 stretch of work in 1 repo. Work in another repo starts gated.
    def test_auto_ends_in_another_repo(self):
        other = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, other, True)
        subprocess.run(["git", "init", "-q"], cwd=other, env=self.env, check=True)
        self.prompt("auto on")

        self.assertIn("gated", self.show("--session", "one", cwd=other))
        self.assertIn("auto", self.show("--session", "one"))

    # The hook only gets its own folder. A folder outside any repo, like the parent of the checkout, belongs to no
    # repo, so it never ends auto on either side.
    def test_auto_stays_in_a_folder_outside_any_repo(self):
        self.prompt("auto on")

        self.assertIn("auto", self.show("--session", "one", cwd=self.outside))
        self.prompt("fix the build", cwd=self.outside)
        self.assertEqual(self.prompt_output, "")
        self.assertIn("auto", self.show("--session", "one"))

    def test_auto_said_outside_any_repo_stays_in_a_repo(self):
        self.prompt("auto on", cwd=self.outside)

        self.assertIn("auto", self.show("--session", "one"))

    # A worktree belongs to the repo of its main checkout. The stretch goes on there.
    def test_auto_stays_in_a_worktree_of_the_same_repo(self):
        worktree = self.add_worktree()
        self.prompt("auto on")

        self.assertIn("auto", self.show("--session", "one", cwd=worktree))

    # The first prompt in the other repo prints that auto ended, once.
    def test_prompt_in_another_repo_prints_the_knob_line(self):
        other = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, other, True)
        subprocess.run(["git", "init", "-q"], cwd=other, env=self.env, check=True)
        self.prompt("auto on")

        self.assertEqual(self.prompt("fix the build", cwd=other), "auto ended: another repo\nknobs: terse full, gated")
        self.prompt("fix the build", cwd=other)
        self.assertEqual(self.prompt_output, "")
        self.assertIn("gated", self.show("--session", "one"))

    def test_set_writes_the_repo_file(self):
        result = self.run_script("set", "issues", "never")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.read_json(self.repo_file()), {"issues": "never"})

    def test_set_with_user_flag_writes_the_user_file(self):
        self.run_script("set", "docs", "on", "--user")

        self.assertEqual(self.read_json(self.user_file()), {"docs": "on"})
        self.assertFalse(os.path.exists(self.repo_file()))

    def test_set_takes_a_model_and_an_effort(self):
        self.run_script("set", "review-model", "big-model", "low")

        self.assertEqual(self.read_json(self.repo_file()), {"review-model": "big-model low"})

    def test_work_model_takes_a_model_and_an_effort(self):
        result = self.run_script("set", "work-model", "mid-model", "high")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.read_json(self.repo_file()), {"work-model": "mid-model high"})
        self.assertIn("work-model mid-model high", self.show())

    def test_set_refuses_an_unknown_knob_or_value(self):
        for args in (["colour", "blue"], ["docs", "fast"], ["loop", "strict"], ["review-model"],
                     ["work-model", "mid-model", "fast"]):
            with self.subTest(args=args):
                result = self.run_script("set", *args)
                self.assertEqual(result.returncode, 1)
                self.assertTrue(result.stderr.strip())
        self.assertFalse(os.path.exists(self.repo_file()))

    def test_set_refuses_autonomy(self):
        result = self.run_script("set", "autonomy", "auto")

        self.assertEqual(result.returncode, 1)
        self.assertIn("autonomy", result.stderr)

    def test_data_flag_wins_over_the_environment(self):
        other = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, other, True)
        self.run_script("--data", other, "set", "docs", "on", "--user")

        self.assertEqual(self.read_json(os.path.join(other, "knobs.json")), {"docs": "on"})

    def test_broken_files_and_events_fall_back_to_defaults(self):
        os.makedirs(os.path.dirname(self.repo_file()))
        with open(self.repo_file(), "w", encoding="utf-8") as file:
            file.write("{not json")

        self.assertEqual(self.show(), "knobs: terse full, gated")
        result = self.run_script("prompt", stdin="not json")
        self.assertEqual(result.returncode, 0, result.stderr)



# The prompt and session hooks also bring back the terse-replies rules.
class TerseReminder(KnobsCase):
    def end_turn(self, message, session="one"):
        event = {"hook_event_name": "Stop", "session_id": session, "stop_hook_active": False,
                 "last_assistant_message": message, "cwd": self.repo}
        subprocess.run([NODE, CHECK], input=json.dumps(event), capture_output=True, encoding="utf-8", env=self.env,
                       cwd=self.repo, check=True)

    # After a reply with a hard finding, the next prompt gets the broken rule once. The session start already
    # gave the full rules, so they stay out.
    def test_hard_finding_brings_back_the_broken_rule_once(self):
        self.end_turn(LONG_GATE)

        self.assertEqual(self.prompt("next task"), "Last reply broke: gate is 19 lines, max 12.")
        self.assertLess(len(self.prompt_output), 160)
        self.prompt("next task")
        self.assertEqual(self.prompt_output, "")

    # A broken rule only comes back in the session of the reply that broke it.
    def test_hard_finding_of_another_session_stays_out(self):
        self.end_turn(LONG_GATE, session="two")
        self.prompt("next task", session="one")

        self.assertEqual(self.prompt_output, "")
        self.assertIn("gate is 19 lines, max 12", self.prompt("next task", session="two"))

    def test_soft_finding_prints_nothing(self):
        self.end_turn("6 files.\n" + "\n".join(f"- `f{index}.py`" for index in range(6)))
        self.prompt("next task")

        self.assertEqual(self.prompt_output, "")

    def test_session_start_gives_the_full_rules_of_the_level_and_the_knobs(self):
        self.prompt("terse ultra")
        text = self.session()

        self.assertIn("TERSE ULTRA", text)
        self.assertIn("`path:l:c`", text)
        self.assertIn("knobs: terse ultra, gated", text)
        self.assertNotIn("reload", text)

    # The reminder stands alone in the context, so it can't point at rules "below" that aren't there.
    def test_session_start_names_the_level_in_effect_without_pointing_at_the_skill(self):
        for level in ("lite", "full", "ultra"):
            with self.subTest(level=level):
                self.prompt(f"terse {level}")
                text = self.session()
                self.assertIn(f"TERSE {level.upper()} ", text)
                self.assertNotIn("below", text)

    def test_session_start_with_terse_off_only_gives_the_knobs(self):
        self.prompt("normal replies")

        self.assertEqual(self.session(cwd=self.outside), "knobs: terse off, gated")

    def test_session_start_shows_a_style_knob_only_once_it_is_saved(self):
        self.assertTrue(self.session(cwd=self.outside).endswith("knobs: terse full, gated"))

        self.run_script("set", "dashes", "off", "--user")

        self.assertTrue(self.session(cwd=self.outside).endswith("knobs: terse full, gated, dashes off"))

    # After a compaction the skills come back in order, then the house brief and the last ledger record.
    def test_compaction_names_the_reload_order_house_brief_and_last_record(self):
        self.write_house_brief()
        subprocess.run([NODE, LEDGER, "add", "build", "parser test fails"], cwd=self.repo, env=self.env, check=True,
                       capture_output=True)
        text = self.session("compact")

        self.assertIn("reload: terse-replies, repo-writing, code-comments, work-loop", text)
        self.assertIn("house.md", text)
        self.assertIn("build: parser test fails", text)

    def test_cycle_is_reloaded_after_a_compaction(self):
        cycle = os.path.join(SKILLS, "work-loop", "references", "cycle.md")

        self.assertTrue(os.path.isfile(cycle))
        self.assertIn(f"reload: terse-replies, repo-writing, code-comments, work-loop, then read {cycle}",
                      self.session("compact").splitlines())

    # The record may be from a commit finished long ago, so the line starts with the commit it belongs to.
    def test_compaction_names_the_commit_of_the_last_record(self):
        subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.com", "-c", "commit.gpgsign=false",
                        "commit", "-q", "--allow-empty", "-m", "Start"], cwd=self.repo, env=self.env, check=True)
        subprocess.run([NODE, LEDGER, "add", "build", "parser test fails"], cwd=self.repo, env=self.env, check=True,
                       capture_output=True)

        self.assertRegex(self.session("compact"), r"(?m)^ledger: [0-9a-f]{7} build: parser test fails$")

    # The reload line above it already has the path of cycle.md.
    def test_compaction_without_house_brief_or_ledger_names_the_reload_order_and_the_setup(self):
        text = self.session("compact")

        self.assertIn("reload: terse-replies, repo-writing, code-comments, work-loop", text)
        self.assertIn('house brief: none yet, read "Setup" in cycle.md before any work on the repo', text)
        self.assertNotIn("ledger", text)

    def test_repo_without_a_house_brief_gets_the_setup_line(self):
        cycle = os.path.join(SKILLS, "work-loop", "references", "cycle.md")
        for source in ("startup", "resume", "clear", "fork"):
            with self.subTest(source=source):
                self.assertIn(f'house brief: none yet, read "Setup" in {cycle} before any work on the repo '
                              "(a plain question doesn't need it)", self.session(source).splitlines())

    def test_repo_with_a_house_brief_gets_no_setup_line(self):
        self.write_house_brief()
        worktree = self.add_worktree()
        for cwd in (self.repo, worktree):
            for source in ("startup", "resume", "clear", "compact", "fork"):
                with self.subTest(cwd=cwd, source=source):
                    self.assertNotIn("Setup", self.session(source, cwd=cwd))

    def test_folder_outside_a_repo_gets_no_setup_line(self):
        for source in ("startup", "compact"):
            with self.subTest(source=source):
                self.assertNotIn("house brief", self.session(source, cwd=self.outside))

    def test_resume_and_fork_give_the_house_brief_without_the_reload_order(self):
        self.write_house_brief()
        for source in ("resume", "fork"):
            with self.subTest(source=source):
                text = self.session(source)
                self.assertIn("house.md", text)
                self.assertNotIn("reload", text)

    # Auto mode lasts for 1 stretch of work. A resumed session starts gated again, a compaction keeps it.
    def test_resume_ends_auto_and_compaction_keeps_it(self):
        self.prompt("auto on")
        self.session("compact")
        self.assertIn("auto", self.show("--session", "one"))

        self.session("resume")
        self.assertIn("gated", self.show("--session", "one"))


# Only hooks get CLAUDE_PLUGIN_DATA, so the session hook exports the folder to the Bash commands of the session.
class DataFolderInTheSession(KnobsCase):
    def setUp(self):
        super().setUp()
        self.env_file = os.path.join(self.outside, "env.sh")
        self.env["CLAUDE_ENV_FILE"] = self.env_file

    def write_env_file(self, text):
        with open(self.env_file, "w", encoding="utf-8") as file:
            file.write(text)

    def read_env_file(self):
        with open(self.env_file, encoding="utf-8") as file:
            return file.read()

    def use_data_folder(self, name):
        self.data_folder = os.path.join(self.data, name)
        os.makedirs(self.data_folder)
        self.env["CLAUDE_PLUGIN_DATA"] = self.data_folder

    def test_session_hook_writes_the_data_folder_to_the_env_file(self):
        self.session()

        self.assertEqual(self.read_env_file(), f"export LOTER_DATA='{self.data}'\n")

    # PowerShell only gets the variables when each quoted part is in plain single or double quotes.
    def test_quote_in_the_folder_goes_in_double_quotes(self):
        self.use_data_folder("it's $HOME")
        self.session()

        self.assertEqual(self.read_env_file(), f"""export LOTER_DATA='{self.data}{os.sep}it'"'"'s $HOME'\n""")

    @unittest.skipIf(shutil.which("bash") is None, "bash is not installed")
    def test_prose_check_in_the_session_follows_the_user_file(self):
        self.use_data_folder("it's a $HOME folder")
        self.write_json(os.path.join(self.data_folder, "knobs.json"), {"dashes": "off"})
        self.session()
        env = dict(self.env, CLAUDE_PLUGIN_DATA="", PYTHONIOENCODING="utf-8")
        draft = os.path.join(self.outside, "draft.md")
        with open(draft, "w", encoding="utf-8") as file:
            file.write("the scan \u2014 then\n")

        for setup, findings in (("", 0), ('source "$0"; ', 1)):
            with self.subTest(setup=setup):
                result = subprocess.run(["bash", "-c", setup + '"$@"', self.env_file, sys.executable, PROSE_CHECK,
                                         draft], cwd=self.outside, env=env, capture_output=True, encoding="utf-8")
                self.assertEqual(result.stdout.count("hard: em or en dash"), findings, result.stderr)

    def test_second_session_start_keeps_1_line(self):
        self.session()
        self.session("resume")
        self.session("compact")

        self.assertEqual(self.read_env_file().count("LOTER_DATA"), 1)

    def test_lines_of_other_hooks_stay(self):
        for text in ("export NODE_ENV=production\n", "export NODE_ENV=production"):
            with self.subTest(text=text):
                self.write_env_file(text)
                self.session()

                self.assertEqual(self.read_env_file(),
                                 f"export NODE_ENV=production\nexport LOTER_DATA='{self.data}'\n")

    def test_nothing_is_written_without_an_env_file_or_a_data_folder(self):
        for name in ("CLAUDE_ENV_FILE", "CLAUDE_PLUGIN_DATA"):
            with self.subTest(missing=name), tempfile.TemporaryDirectory() as home:
                # `os.homedir()` reads HOME, or USERPROFILE on Windows
                self.env = dict(self.env, HOME=home, USERPROFILE=home, LOTER_DATA=self.data,
                                CLAUDE_ENV_FILE=self.env_file, CLAUDE_PLUGIN_DATA=self.data)
                del self.env[name]
                self.session()

                self.assertEqual(os.listdir(self.outside), [])

    def test_unwritable_env_file_keeps_the_session_start(self):
        self.env["CLAUDE_ENV_FILE"] = self.outside

        self.assertIn("knobs: terse full, gated", self.session())

    def test_scripts_read_the_exported_folder_after_the_plugin_folder(self):
        self.write_json(self.user_file(), {"docs": "on"})
        with open(os.path.join(self.data, "slips.jsonl"), "w", encoding="utf-8") as file:
            file.write('{"time": "2020-01-01T00:00:00Z", "rule": "dash"}\n')

        for args, plugin, exported, found in (([], "", self.data, True), ([], self.outside, self.data, False),
                                              (["--data", self.outside], "", self.data, False)):
            with self.subTest(args=args, plugin=plugin):
                self.env.update(CLAUDE_PLUGIN_DATA=plugin, LOTER_DATA=exported)
                slips = subprocess.run([NODE, STATUS, *args, "--days", "36500"], env=self.env, capture_output=True,
                                       encoding="utf-8", check=True).stdout

                self.assertEqual("docs on" in self.show(*args), found)
                self.assertEqual("slips in 36500 days: 1" in slips, found)

    def test_show_and_set_warn_when_the_data_folder_is_not_known(self):
        self.env.update(CLAUDE_PLUGIN_DATA="", LOTER_DATA="", HOME=self.outside, USERPROFILE=self.outside)
        for args in (["show"], ["set", "dashes", "off", "--user"]):
            with self.subTest(args=args):
                result = self.run_script(*args)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(os.path.join(self.outside, ".claude"), result.stderr)
                self.assertIn("--data", result.stderr)

                self.assertEqual(self.run_script("--data", self.data, *args).stderr, "")


def table_rows(path, heading):
    """Returns the cells of each row of the first table under the heading."""
    with open(path, encoding="utf-8") as file:
        section = file.read().split(f"\n## {heading}\n", 1)[1].split("\n## ", 1)[0]
    rows = [line.strip("|").split("|") for line in section.splitlines() if line.startswith("|")]
    return [[cell.strip() for cell in row] for row in rows[2:]]


def code_spans(cell):
    return re.findall(r"`([^`]+)`", cell)


# The knob tables of work-ethic, work-loop and terse-replies have to match the script.
class KnobTables(KnobsCase):
    def test_every_phrase_in_the_work_ethic_table_sets_its_knob(self):
        for names, phrases in (row[:2] for row in table_rows(os.path.join(SKILLS, "work-ethic", "SKILL.md"), "Knobs")):
            knob = code_spans(names)[0]
            for phrase in code_spans(phrases):
                if "<" in phrase:
                    continue
                value = {"normal replies": "off", "auto on": "auto", "auto off": "gated"}.get(phrase,
                                                                                             phrase.split(" ", 1)[1])
                with self.subTest(phrase=phrase):
                    self.prompt(phrase)
                    self.assertEqual(json.loads(self.show("--json", "--session", "one"))[knob], value)

    # The text under the table calls the knobs without a default "the last 6 knobs".
    def test_work_ethic_table_lists_every_knob_and_ends_with_the_style_knobs(self):
        rows = table_rows(os.path.join(SKILLS, "work-ethic", "SKILL.md"), "Knobs")
        names = [name for row in rows for name in code_spans(row[0])]
        listed = self.run_script("set", "colour", "blue").stderr.strip().split("Knobs: ", 1)[1].rstrip(".")

        self.assertEqual(names, listed.split(", "))
        self.assertEqual([name for name in names if name not in json.loads(self.show("--json"))], names[-6:])
        self.assertEqual({code_spans(row[0])[0]: code_spans(row[1]) for row in rows[-6:]},
                         {name: [f"{name} {value}" for value in values] for name, values in STYLE_KNOBS.items()})

    def test_defaults_match_the_work_loop_and_terse_tables(self):
        knobs = json.loads(self.show("--json"))
        for names, _, default, _ in table_rows(os.path.join(SKILLS, "work-loop", "SKILL.md"), "Knobs"):
            for knob in code_spans(names):
                with self.subTest(knob=knob):
                    self.assertEqual(knobs[knob], code_spans(default)[0] if "`" in default else default[4:])
        terse = [row[1] for row in table_rows(os.path.join(SKILLS, "terse-replies", "SKILL.md"), "Levels")
                 if "(default)" in row[1]]
        self.assertEqual(terse, [f"{knobs['terse']} (default)"])


class PluginHooks(unittest.TestCase):
    def test_hooks_run_on_their_events_and_every_script_exists(self):
        hooks = PLUGIN["hooks"]
        root = os.path.dirname(SKILLS)

        self.assertEqual(sorted(hooks), ["PostToolUse", "PostToolUseFailure", "PreToolUse", "SessionStart", "Stop",
                                         "UserPromptSubmit"])
        # knobs.js reads the source itself, so a matcher would only drop sources like `fork`.
        self.assertNotIn("matcher", hooks["SessionStart"][0])
        self.assertEqual([(group["matcher"], hook.get("if"), hook["command"].rsplit("/", 1)[1].replace('"', ""))
                          for group in hooks["PreToolUse"] for hook in group["hooks"]],
                         [("Bash", "Bash(git *)", "commit-guard.js"),
                          # Without Monitor in the matcher, a Monitor command comes in as a foreground Bash call.
                          ("Bash|Monitor", "Bash(sleep *)", "command-guard.js wait"),
                          # Without a space before the `*`, the pattern matches `gh.exe` too.
                          ("Bash|Monitor", "Bash(gh*)", "command-guard.js rebase"),
                          # `Bash(git push*)` doesn't match `git -C <folder> push`.
                          ("Bash|Monitor", "Bash(git *)", "command-guard.js push"),
                          ("PowerShell", "PowerShell(git *)", "commit-guard.js"),
                          ("PowerShell", None, "command-guard.js")])
        self.assertEqual([(group["matcher"], hook.get("if"), hook["command"].rsplit("/", 1)[1].replace('"', ""))
                          for group in hooks["PostToolUse"] for hook in group["hooks"]],
                         [("Bash", "Bash(gh*)", "command-guard.js subscribe"),
                          ("PowerShell", "PowerShell(gh*)", "command-guard.js subscribe")])
        self.assertEqual(hooks["PostToolUseFailure"], hooks["PostToolUse"])
        for event, groups in hooks.items():
            for group in groups:
                for hook in group["hooks"]:
                    script = hook["command"].split('"')[1].replace("${CLAUDE_PLUGIN_ROOT}", root)
                    with self.subTest(event=event, script=script):
                        self.assertTrue(os.path.exists(script))


if __name__ == "__main__":
    unittest.main()
