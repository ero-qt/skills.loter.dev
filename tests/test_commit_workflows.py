"""Tests for the workflow scripts in skills/work-loop/workflows, run with `python3 -m unittest`.

Each script runs in tests/workflow_harness.js, which stands in for the workflow runtime and returns a set reply for
each agent label. skills/work-loop/scripts/generate-workflows.js writes the scripts from 1 shared body.
"""

import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest

from manifests import PLUGIN

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
FOLDER = os.path.join(ROOT, "skills", "work-loop", "workflows")
GENERATOR = os.path.join(ROOT, "skills", "work-loop", "scripts", "generate-workflows.js")
HARNESS = os.path.join(ROOT, "tests", "workflow_harness.js")
NODE = shutil.which("node") or "node"
NO_NODE = "node is not installed"
FOCUS = "Focus exclusively on work. Send no or very few messages between swaths of tool calls."
COMMIT_WORKFLOWS = ["commit-s", "commit-m", "commit-l"]
PR_WORKFLOWS = ["pr-m", "pr-l"]

ARGS = {
    "subject": "Add a parser for config files",
    "docs": "repo",
    "spec": "The tool reads a config file and prints the merged settings.",
    "houseBrief": "/repo/.git/work-loop/house.md",
    "briefs": "/skills/work-loop/references/stage-briefs.md",
    "ci": ["python3 -m unittest", "ruff check ."],
    "base": "main",
    "models": {
        "review": {"model": "review-model"},
        "work": {"model": "work-model"},
    },
}

PLAN = {
    "files": ["config.py", "tests/test_config.py"],
    "publicShape": "parse(text) -> dict",
    "tests": [{"name": "test_empty_file", "pins": "an empty file gives no settings"}],
    "risks": [],
    "docs": ["CHANGELOG.md"],
    "research": [{"source": "https://docs.python.org/3/library/tomllib.html", "date": "2026-11-16",
                  "finding": "tomllib parses TOML, 0 lines by hand"}],
    "angles": ["a key that appears in both files"],
}

REPLIES = {
    "plan": PLAN,
    "build": {"command": "python3 -m unittest tests.test_config", "tests": ["test_empty_file"],
              "assertion": "test_empty_file: expected {} but was None",
              "green": True, "staged": ["config.py", "tests/test_config.py"],
              "commands": [{"command": "python3 -m unittest", "lastLine": "OK"},
                           {"command": "ruff check .", "lastLine": "All checks passed!"}],
              "docs": [{"file": "CHANGELOG.md", "change": "+1 line"}]},
    "harden:attack": {"testsAdded": 4, "bugsFixed": [{"test": "test_bom", "fix": "strip the BOM"}],
                      "survived": ["a 1 GB file", "a file with CRLF line endings"], "green": True},
    "harden:polish": {"simplify": {"cuts": [{"what": "inlined read_text helper", "linesBefore": 12, "linesAfter": 3}],
                                   "checked": "helpers, options, checks"},
                      "style": {"format": 0, "lint": 0, "brief": {"passed": 12, "total": 12}, "siblings": ["env.py"]},
                      "docs": [{"file": "CHANGELOG.md", "change": "+1"}, {"file": "README.md", "none": "internal"}],
                      "green": True},
    "review:all": {"verdict": "1 finding", "findings": [
        {"severity": "bug", "location": "config.py:4", "finding": "crashes on a BOM", "trigger": "\\ufeffa=1"}]},
    "review:correctness": {"verdict": "1 bug", "findings": [
        {"severity": "bug", "location": "config.py:4", "finding": "crashes on a BOM", "trigger": "\\ufeffa=1"}]},
    "review:design": {"verdict": "clean", "findings": [
        {"severity": "nit", "location": "config.py:1", "finding": "import order", "trigger": "line 1"}]},
    "review:tests": {"verdict": "clean", "findings": []},
    "review:prose": {"verdict": "1 prose", "findings": [
        {"severity": "prose", "location": "config.py:2", "finding": "comment says 'knows'", "trigger": "line 2"}]},
    "fix": {"fixed": [{"finding": "crashes on a BOM", "change": "strip the BOM"}],
            "rebutted": [{"finding": "comment says 'knows'", "why": "the line is a quote"}], "green": True},
}


def script(workflow):
    return os.path.join(FOLDER, f"{workflow}.js")


def run(workflow="commit-l", args=None, replies=None, **changes):
    payload = {"script": script(workflow), "args": dict(args or ARGS, **changes),
               "replies": REPLIES if replies is None else replies}
    process = subprocess.run([NODE, HARNESS], input=json.dumps(payload), capture_output=True, encoding="utf-8")
    if process.returncode != 0:
        raise AssertionError(process.stderr)
    return json.loads(process.stdout)


def generator(*options):
    return subprocess.run([NODE, GENERATOR, *options], capture_output=True, encoding="utf-8")


def labels(output):
    return [call["label"] for call in output["calls"]]


def stages(output):
    return [record["stage"] for record in output["result"]["records"]]


def proof(output, stage):
    return next(record["proof"] for record in output["result"]["records"] if record["stage"] == stage)


def skips(output):
    return [record["proof"] for record in output["result"]["records"] if record["stage"] == "skip"]


def call(output, label):
    return next(item for item in output["calls"] if item["label"] == label)


def replies_with(**changes):
    replies = dict(REPLIES)
    replies.update(changes)
    return replies


def attacked(**changes):
    return replies_with(**{"harden:attack": dict(REPLIES["harden:attack"], **changes)})


def polished(**changes):
    return replies_with(**{"harden:polish": dict(REPLIES["harden:polish"], **changes)})


def polish_without(part):
    reply = dict(REPLIES["harden:polish"])
    del reply[part]
    return replies_with(**{"harden:polish": reply})


@unittest.skipIf(shutil.which("node") is None, NO_NODE)
class Stages(unittest.TestCase):
    # commit-l runs every agent stage: Harden before the review, 4 review lenses at the same time, then a fix round
    # for the findings.
    def test_commit_l_runs_every_stage_in_order(self):
        output = run("commit-l")

        self.assertIsNone(output["error"])
        self.assertEqual(output["result"]["status"], "done")
        self.assertEqual(labels(output), ["plan", "build", "harden:attack", "harden:polish", "review:correctness",
                                          "review:design", "review:tests", "review:prose", "fix"])
        self.assertEqual(stages(output), ["plan", "build", "harden", "docs", "review", "fix"])

    # The main session's PR plan has the entry of an M commit, which makes a Plan agent in commit-m pointless.
    def test_commit_m_runs_build_harden_1_review_and_fix(self):
        output = run("commit-m")

        self.assertEqual(output["result"]["status"], "done")
        self.assertEqual(labels(output), ["build", "harden:attack", "harden:polish", "review:all", "fix"])
        self.assertEqual(stages(output), ["build", "harden", "docs", "review", "fix"])

    def test_commit_m_build_gets_the_spec_and_no_plan(self):
        output = run("commit-m")

        self.assertNotIn("Plan:", call(output, "build")["prompt"])
        self.assertIn(ARGS["spec"], call(output, "build")["prompt"])
        self.assertNotIn("Angles from the plan", call(output, "harden:attack")["prompt"])

    # A pr workflow has 1 spec for the whole series, so pr-m plans the files and tests of each commit.
    def test_pr_m_starts_with_the_plan(self):
        series = [dict(SERIES[1]), dict(SERIES[1], subject="Print the merged settings")]
        plan = dict(PLAN, commits=[dict(commit, files=[], tests=[]) for commit in series])

        self.assertEqual(labels(run_pr("pr-m", series=series, replies=pr_replies(plan=plan)))[0], "plan")

    # The reviewers read what Harden changed, so nothing that changes the code runs after the fix round.
    def test_harden_runs_before_the_review_and_nothing_runs_after_fix(self):
        for workflow in ("commit-m", "commit-l"):
            with self.subTest(workflow=workflow):
                order = labels(run(workflow))
                self.assertLess(order.index("build"), order.index("harden:attack"))
                self.assertEqual(order.index("harden:attack") + 1, order.index("harden:polish"))
                self.assertTrue(order[order.index("harden:polish") + 1].startswith("review:"))
                self.assertEqual(order[-1], "fix")

    # The review lenses don't depend on each other, so they start at the same time. The 2 agents of Harden run one
    # after the other, because the polish works on what the attack left.
    def test_only_the_review_agents_run_at_the_same_time(self):
        for output in [run(workflow) for workflow in COMMIT_WORKFLOWS] + [run_pr(workflow) for workflow in PR_WORKFLOWS]:
            with self.subTest(workflow=output["meta"]["name"]):
                for item in output["calls"]:
                    self.assertEqual(item["parallel"], item["label"].startswith("review:"), item["label"])

    # The attack runs in its own agent, which didn't write the code. The cuts and the style work on code that passed
    # its tests, and the docs come last, so they match the code the reviewers see.
    def test_harden_prompts_list_the_passes_of_the_workflow(self):
        for workflow in ("commit-m", "commit-l"):
            with self.subTest(workflow=workflow):
                self.assertRegex(call(run(workflow), "harden:attack")["prompt"], r"\n\nPasses: attack(\n|$)")
        self.assertIn("Passes: simplify, style, docs\n", call(run("commit-l"), "harden:polish")["prompt"])
        self.assertIn("Passes: style, docs\n", call(run("commit-m"), "harden:polish")["prompt"])
        self.assertIn("Passes: simplify, style\n",
                      call(run("commit-l", docs="off", replies=polished(docs=[])), "harden:polish")["prompt"])
        self.assertIn("Passes: style, docs\n", call(run_pr("pr-m"), "harden:polish")["prompt"])
        self.assertIn("Passes: simplify, style, docs\n", call(run_pr("pr-l"), "harden:polish")["prompt"])

    # The plan sees where the change can break before the code exists, so its angles go to the attack.
    def test_attack_prompt_has_the_angles_of_the_plan(self):
        output = run("commit-l")

        self.assertIn("\n\nAngles from the plan:\n- a key that appears in both files", call(output, "harden:attack")["prompt"])
        self.assertNotIn("Angles from the plan", call(output, "harden:polish")["prompt"])

    def test_plan_without_angles_adds_no_angle_line(self):
        attack = call(run("commit-l", replies=replies_with(plan=dict(PLAN, angles=[]))), "harden:attack")["prompt"]

        self.assertNotIn("Angles from the plan", attack)

    # The UI rows of the angle table are for what a person can do to a UI, so only a change to a UI gets them.
    def test_ui_change_gets_the_ui_angles(self):
        output = run("commit-l", ui=True)

        self.assertIn("\n\nUI: yes", call(output, "harden:attack")["prompt"])
        self.assertNotIn("UI: yes", call(output, "harden:polish")["prompt"])
        self.assertNotIn("UI: yes", call(run("commit-l"), "harden:attack")["prompt"])

    # The plan comes before any code, so the docs pass runs even when the plan lists no doc.
    def test_docs_pass_runs_when_the_plan_lists_no_doc(self):
        output = run("commit-l", replies=replies_with(plan=dict(PLAN, docs=[])))

        self.assertIn("Passes: simplify, style, docs\n", call(output, "harden:polish")["prompt"])
        self.assertIn("docs", stages(output))

    # commit-s doesn't have a plan or a Harden stage. Its 1 reviewer sees the change and the doc change of Build.
    def test_commit_s_runs_build_1_review_and_fix(self):
        output = run("commit-s")

        self.assertEqual(output["result"]["status"], "done")
        self.assertEqual(labels(output), ["build", "review:all", "fix"])
        self.assertEqual(stages(output), ["build", "docs", "review", "fix"])

    def test_commit_s_build_gets_no_plan_and_makes_the_docs(self):
        output = run("commit-s")
        prompt = call(output, "build")["prompt"]

        self.assertNotIn("Plan:", prompt)
        self.assertIn("no Harden stage", prompt)
        self.assertEqual(proof(output, "docs"), "CHANGELOG.md +1 line")

    def test_commit_s_build_without_a_docs_entry_stops(self):
        output = run("commit-s", replies=replies_with(build=dict(REPLIES["build"], docs=[])))

        self.assertEqual(output["result"]["stage"], "build")
        self.assertIn("docs", output["result"]["reason"])
        self.assertNotIn("review:all", labels(output))

    def test_commit_s_at_docs_off_writes_no_docs_record(self):
        output = run("commit-s", docs="off")

        self.assertNotIn("no Harden stage", call(output, "build")["prompt"])
        self.assertNotIn("docs", stages(output))

    # Build only makes the docs when no Harden stage runs after it.
    def test_build_of_commit_m_and_l_leaves_the_docs_to_harden(self):
        for workflow in ("commit-m", "commit-l"):
            with self.subTest(workflow=workflow):
                output = run(workflow)
                self.assertNotIn("no Harden stage", call(output, "build")["prompt"])
                self.assertEqual(proof(output, "docs"), "CHANGELOG.md +1, README.md none: internal")

    # A stage with nothing to do starts no agent and only gets a skip record with the reason.
    def test_fix_is_skipped_without_findings_above_nit(self):
        replies = replies_with(**{
            "review:correctness": {"verdict": "clean", "findings": []},
            "review:prose": {"verdict": "clean", "findings": []},
            "review:all": {"verdict": "clean", "findings": [
                {"severity": "nit", "location": "config.py:1", "finding": "import order", "trigger": "line 1"}]},
        })
        for workflow in COMMIT_WORKFLOWS:
            with self.subTest(workflow=workflow):
                output = run(workflow, replies=replies)
                self.assertNotIn("fix", labels(output))
                self.assertNotIn("fix", stages(output))
                self.assertEqual(skips(output), ["fix: no findings"])

    # Docs is a pass of Harden and not a stage, so docs off leaves the pass out and writes no skip record.
    def test_docs_off_leaves_the_docs_pass_out(self):
        for workflow in ("commit-m", "commit-l"):
            with self.subTest(workflow=workflow):
                output = run(workflow, docs="off", replies=polished(docs=[]))
                self.assertNotIn("docs", stages(output))
                self.assertEqual(skips(output), [])
                self.assertIn("Docs: off", call(output, "harden:polish")["prompt"])

    def test_polish_prompt_has_the_docs_knob(self):
        self.assertIn("Docs: on", call(run("commit-l", docs="on"), "harden:polish")["prompt"])

    def test_unknown_docs_value_stops_before_any_agent(self):
        output = run("commit-l", docs="always")

        self.assertEqual(output["result"]["status"], "stopped")
        self.assertIn("always", output["result"]["reason"])
        self.assertEqual(output["calls"], [])

    def test_plan_lists_the_docs_the_change_affects(self):
        schema = call(run("commit-l"), "plan")["schema"]

        self.assertIn("docs", schema["required"])

    def test_plan_lists_the_angles_for_the_attack(self):
        self.assertIn("angles", call(run("commit-l"), "plan")["schema"]["required"])

    # The driver shows the nits in the gate, where the user decides on them.
    def test_nits_come_back_for_the_gate(self):
        output = run("commit-l")

        self.assertEqual([nit["finding"] for nit in output["result"]["nits"]], ["import order"])

    # The fix agent gets the findings it has to judge and not the nits.
    def test_fix_gets_the_findings_above_nit(self):
        prompt = call(run("commit-l"), "fix")["prompt"]

        self.assertIn("crashes on a BOM", prompt)
        self.assertIn("comment says 'knows'", prompt)
        self.assertNotIn("import order", prompt)


SERIES = [
    {"subject": "Add the config parser"},
    {"subject": "Merge the user and repo settings"},
    {"subject": "Print the merged settings"},
]
HASHES = ["a1b2c3d", "b2c3d4e", "c3d4e5f"]


def pr_replies(**changes):
    replies = dict(REPLIES)
    replies["plan"] = dict(PLAN, commits=[dict(commit, files=["config.py"], tests=["test_empty_file"])
                                          for commit in SERIES])
    for number, commit in enumerate(HASHES, 1):
        replies[f"build:{number}"] = dict(REPLIES["build"], commit=commit)
    replies.update(changes)
    return replies


def run_pr(workflow="pr-m", series=SERIES, replies=None, **changes):
    return run(workflow, replies=pr_replies() if replies is None else replies, commits=series, **changes)


@unittest.skipIf(shutil.which("node") is None, NO_NODE)
class PrWorkflows(unittest.TestCase):
    # Each commit can only be built on the one before it, so Build runs once per commit in order. The rest runs
    # once on the whole branch.
    def test_pr_m_builds_every_commit_in_order(self):
        output = run_pr("pr-m")

        self.assertEqual(output["result"]["status"], "done")
        self.assertEqual(labels(output), ["plan", "build:1", "build:2", "build:3", "harden:attack", "harden:polish",
                                          "review:all", "fix"])

    # pr-l has the 4 lenses and the simplify pass of L. pr-m has 1 lens and no simplify pass.
    def test_pr_l_runs_4_lenses_and_simplify(self):
        large = run_pr("pr-l")

        self.assertEqual(labels(large), ["plan", "build:1", "build:2", "build:3", "harden:attack", "harden:polish",
                                         "review:correctness", "review:design", "review:tests", "review:prose", "fix"])
        self.assertIn("simplify", call(large, "harden:polish")["prompt"])
        self.assertNotIn("simplify", call(run_pr("pr-m"), "harden:polish")["prompt"])

    def test_pr_workflows_need_their_commits(self):
        for workflow in PR_WORKFLOWS:
            for commits in (None, []):
                with self.subTest(workflow=workflow, commits=commits):
                    output = run(workflow, commits=commits)
                    self.assertEqual(output["result"]["stage"], "start")
                    self.assertIn("commits", output["result"]["reason"])
                    self.assertEqual(output["calls"], [])

    # Build matches the plan entries to the commits by their place, so another number can't work.
    def test_plan_with_another_number_of_commits_stops_before_build(self):
        replies = pr_replies(plan=dict(PLAN, commits=pr_replies()["plan"]["commits"][:2]))
        output = run_pr(replies=replies)

        self.assertEqual(output["result"]["stage"], "plan")
        self.assertIn("2", output["result"]["reason"])
        self.assertIn("3", output["result"]["reason"])
        self.assertEqual(labels(output), ["plan"])

    # The next commit can only be built on a committed one. The driver needs the hash of each commit the run made,
    # also on a stop.
    def test_build_that_didnt_commit_stops(self):
        build = dict(REPLIES["build"])
        output = run_pr(replies=pr_replies(**{"build:2": build}))

        self.assertEqual(output["result"]["stage"], "build")
        self.assertTrue(output["result"]["reason"].startswith("build:2: "))
        self.assertNotIn("build:3", labels(output))
        self.assertEqual(output["result"]["commits"], [{"subject": SERIES[0]["subject"], "hash": HASHES[0]}])

    # The reason names the commit, so the driver knows which Build to run again.
    def test_pr_build_stops_name_their_commit(self):
        for reply in (None, dict(REPLIES["build"], commit=HASHES[1], green=False),
                      dict(REPLIES["build"], commit=HASHES[1], assertion="")):
            with self.subTest(reply=reply and {key: reply[key] for key in ("green", "assertion")}):
                output = run_pr(replies=pr_replies(**{"build:2": reply}))
                self.assertEqual(output["result"]["stage"], "build")
                self.assertTrue(output["result"]["reason"].startswith("build:2: "), output["result"]["reason"])
                self.assertNotIn("build:3", labels(output))

    def test_pr_build_records_have_the_commit(self):
        builds = [record["proof"] for record in run_pr()["result"]["records"] if record["stage"] == "build"]

        self.assertEqual(len(builds), 3)
        self.assertEqual(builds[0], "1/3 a1b2c3d fails: test_empty_file: expected {} but was None; "
                                    "passes: OK; All checks passed!")

    def test_build_prompt_names_its_commit(self):
        prompt = call(run_pr(), "build:2")["prompt"]

        self.assertIn("2/3: Merge the user and repo settings. Commit it", prompt)
        self.assertIn("a1b2c3d", prompt)

    def test_later_stages_get_the_hashes_and_the_branch_diff(self):
        output = run_pr()

        for label in ["harden:attack", "harden:polish", "review:all", "fix"]:
            with self.subTest(label=label):
                prompt = call(output, label)["prompt"]
                self.assertIn("main..HEAD", prompt)
                for commit in HASHES:
                    self.assertIn(commit, prompt)

    # Each commit of the series gets its own doc change, also when a Harden stage runs after the last one.
    def test_pr_build_makes_the_docs_of_its_commit(self):
        output = run_pr()

        for number in (1, 2, 3):
            with self.subTest(commit=number):
                self.assertIn("return `docs`", call(output, f"build:{number}")["prompt"])
        docs = [record["proof"] for record in output["result"]["records"] if record["stage"] == "docs"]
        self.assertEqual(docs, ["1/3 CHANGELOG.md +1 line", "2/3 CHANGELOG.md +1 line", "3/3 CHANGELOG.md +1 line",
                                "CHANGELOG.md +1, README.md none: internal"])

    def test_resume_note_for_1_commit_leaves_the_others_alone(self):
        plain = run_pr()["calls"]
        resumed = run_pr(resumeNotes={"build:2": "the parser test is already written"})["calls"]

        for before, after in zip(plain, resumed):
            if after["label"] == "build:2":
                self.assertIn("the parser test is already written", after["prompt"])
            else:
                self.assertEqual(before["prompt"], after["prompt"])

    def test_pr_run_returns_its_commits(self):
        for workflow in PR_WORKFLOWS:
            with self.subTest(workflow=workflow):
                commits = run_pr(workflow)["result"]["commits"]
                self.assertEqual(commits, [{"subject": commit["subject"], "hash": sha}
                                           for commit, sha in zip(SERIES, HASHES)])

    def test_commit_run_returns_no_commits(self):
        for workflow in COMMIT_WORKFLOWS:
            with self.subTest(workflow=workflow):
                self.assertNotIn("commits", run(workflow)["result"])

    # A commit workflow hands the change back staged. The driver commits it after the gate.
    def test_commit_workflow_build_doesnt_commit(self):
        for workflow in COMMIT_WORKFLOWS:
            with self.subTest(workflow=workflow):
                output = run(workflow)
                self.assertNotIn("Commit it", call(output, "build")["prompt"])
                self.assertNotIn("commit", call(output, "build")["schema"]["required"])

    def test_pr_workflow_at_docs_off_builds_without_docs(self):
        output = run_pr(docs="off", replies=pr_replies(**{"harden:polish": dict(REPLIES["harden:polish"], docs=[])}))

        self.assertEqual(output["result"]["status"], "done")
        for number in (1, 2, 3):
            with self.subTest(commit=number):
                self.assertNotIn("return `docs`", call(output, f"build:{number}")["prompt"])
        self.assertNotIn("docs", stages(output))

    def test_plan_without_commits_stops_before_build(self):
        output = run_pr(replies=pr_replies(plan=PLAN))

        self.assertEqual(output["result"]["stage"], "plan")
        self.assertEqual(labels(output), ["plan"])

    # A note for 1 agent is more precise than a note for its whole stage, so it wins.
    def test_note_for_the_label_wins_over_the_note_for_the_stage(self):
        output = run_pr(resumeNotes={"build": "every commit has its test", "build:2": "the parser test is written"})

        self.assertIn("Resume note: the parser test is written", call(output, "build:2")["prompt"])
        self.assertNotIn("every commit has its test", call(output, "build:2")["prompt"])
        self.assertIn("Resume note: every commit has its test", call(output, "build:3")["prompt"])


@unittest.skipIf(shutil.which("node") is None, NO_NODE)
class Records(unittest.TestCase):
    # The failure line comes word for word, so the record shows the test failed before the code existed.
    def test_build_record_has_the_failure_line_and_the_last_lines(self):
        self.assertEqual(proof(run("commit-l"), "build"),
                         "fails: test_empty_file: expected {} but was None; passes: OK; All checks passed!")

    def test_records_follow_the_proof_forms(self):
        output = run("commit-l")

        self.assertEqual(proof(output, "plan"), "2 files, 1 tests, 1 sources")
        self.assertEqual(proof(output, "review"), "3 findings, 2 above nit")
        self.assertEqual(proof(output, "fix"), "1 fixed, 1 rebutted")

    def test_harden_record_joins_its_passes(self):
        self.assertEqual(proof(run("commit-l"), "harden"), "+4 tests, 1 bugs fixed, 2 attacks survived; -9 lines, 1 cuts; "
                                                           "format 0, lint 0, brief 12/12, sibling 1 files")
        self.assertEqual(proof(run("commit-m", replies=polish_without("simplify")), "harden"),
                         "+4 tests, 1 bugs fixed, 2 attacks survived; format 0, lint 0, brief 12/12, sibling 1 files")

    # The attacks the code withstood show how hard the attack tried, also when it found nothing.
    def test_attack_returns_the_attacks_the_code_withstood(self):
        output = run("commit-l", replies=attacked(testsAdded=0, bugsFixed=[]))

        self.assertIn("survived", call(output, "harden:attack")["schema"]["required"])
        self.assertTrue(proof(output, "harden").startswith("+0 tests, 0 bugs fixed, 2 attacks survived; "))

    def test_simplify_without_cuts_records_what_it_checked(self):
        replies = polished(simplify={"cuts": [], "checked": "helpers and options"})

        self.assertIn("; none, checked helpers and options; ", proof(run("commit-l", replies=replies), "harden"))

    def test_simplify_that_adds_lines_records_a_plus(self):
        replies = polished(simplify={"cuts": [{"what": "split the parse loop", "linesBefore": 4, "linesAfter": 7}],
                                     "checked": "helpers"})

        self.assertIn("; +3 lines, 1 cuts; ", proof(run("commit-l", replies=replies), "harden"))

    # The commit guard takes a docs record that starts with `none:` as the reason for a commit without a doc change.
    def test_docs_record_comes_from_the_docs_pass(self):
        cases = [
            (REPLIES["harden:polish"]["docs"], "CHANGELOG.md +1, README.md none: internal"),
            ([{"file": "CHANGELOG.md", "none": "test only"}], "none: CHANGELOG.md: test only"),
            ([{"file": "CHANGELOG.md", "none": "test only"}, {"file": "README.md", "none": "internal"}],
             "none: CHANGELOG.md: test only, README.md: internal"),
        ]
        for docs, expected in cases:
            with self.subTest(expected=expected):
                self.assertEqual(proof(run("commit-l", replies=polished(docs=docs)), "docs"), expected)


SYNC = ["CHANGELOG.md", "docs of other types", "plugin.json <- new files"]
SYNC_DOCS = [{"file": "CHANGELOG.md", "change": "+1 line"}, {"file": "docs of other types", "none": "checked Parser"},
             {"file": "plugin.json", "none": "no file was added"}]
SYNC_PROOFS = ["CHANGELOG.md: +1 line", "docs of other types: none: checked Parser",
               "plugin.json: none: no file was added"]


def sync_proofs(output):
    return [record["proof"] for record in output["result"]["records"] if record["stage"] == "sync"]


# The reply of the agent that makes the docs, which is Build in commit-s and the polish of Harden in the others.
def docs_reply(workflow, docs):
    return replies_with(build=dict(REPLIES["build"], docs=docs)) if workflow == "commit-s" else polished(docs=docs)


def pr_sync_replies(polish_docs=None):
    return pr_replies(**{f"build:{number}": dict(REPLIES["build"], commit=commit, docs=SYNC_DOCS)
                         for number, commit in enumerate(HASHES, 1)},
                      **{"harden:polish": dict(REPLIES["harden:polish"], docs=polish_docs or SYNC_DOCS)})


@unittest.skipIf(shutil.which("node") is None, NO_NODE)
class Sync(unittest.TestCase):
    def test_docs_reply_without_an_entry_for_a_sync_item_stops(self):
        for workflow, stage in (("commit-s", "build"), ("commit-m", "harden"), ("commit-l", "harden")):
            with self.subTest(workflow=workflow):
                output = run(workflow, sync=SYNC, replies=docs_reply(workflow, SYNC_DOCS[:1]))

                self.assertEqual(output["result"]["status"], "stopped")
                self.assertEqual(output["result"]["stage"], stage)
                self.assertIn("docs of other types, plugin.json", output["result"]["reason"])
                self.assertNotIn("CHANGELOG.md", output["result"]["reason"])
                self.assertEqual(sync_proofs(output), [])

    def test_each_sync_target_gets_a_record(self):
        for workflow in COMMIT_WORKFLOWS:
            with self.subTest(workflow=workflow):
                output = run(workflow, sync=SYNC, replies=docs_reply(workflow, SYNC_DOCS))

                self.assertEqual(output["result"]["status"], "done")
                self.assertEqual(sync_proofs(output), SYNC_PROOFS)
                self.assertEqual(proof(output, "docs"), "CHANGELOG.md +1 line, docs of other types none: checked Parser, "
                                                        "plugin.json none: no file was added")

    # The other agents don't return docs entries.
    def test_only_the_agent_that_makes_the_docs_gets_the_sync_items(self):
        for workflow, label in (("commit-s", "build"), ("commit-m", "harden:polish"), ("commit-l", "harden:polish")):
            output = run(workflow, sync=SYNC, replies=docs_reply(workflow, SYNC_DOCS))
            for item in output["calls"]:
                with self.subTest(workflow=workflow, label=item["label"]):
                    self.assertEqual("\n- CHANGELOG.md\n- docs of other types\n- plugin.json <- new files\n" in item["prompt"],
                                     item["label"] == label)
                    self.assertNotIn("add sync", item["prompt"])

    # A reviewer checks whether each reason is true, and the diff doesn't show the reasons.
    def test_reviewers_get_the_sync_answers(self):
        lines = "".join(f"\n- {answer}" for answer in SYNC_PROOFS)
        for workflow in COMMIT_WORKFLOWS:
            output = run(workflow, sync=SYNC, replies=docs_reply(workflow, SYNC_DOCS))
            for item in output["calls"]:
                with self.subTest(workflow=workflow, label=item["label"]):
                    self.assertEqual(f"\n\nSync answers:{lines}" in item["prompt"], item["label"].startswith("review:"))

    def test_absolute_path_answers_its_sync_target(self):
        docs = [{"file": "/repo/CHANGELOG.md", "change": "+1 line"}]

        self.assertEqual(sync_proofs(run("commit-s", sync=["CHANGELOG.md"], replies=docs_reply("commit-s", docs))),
                         ["CHANGELOG.md: +1 line"])
        output = run("commit-s", sync=["LOG.md"], replies=docs_reply("commit-s", docs))
        self.assertIn("LOG.md", output["result"]["reason"])

    # `skills/README.md` ends with `/README.md` too.
    def test_entry_of_a_longer_sync_target_doesnt_answer_a_shorter_one(self):
        skills = {"file": "/repo/skills/README.md", "change": "+2 lines"}
        sync = ["README.md", "skills/README.md"]
        output = run("commit-s", sync=sync, replies=docs_reply("commit-s", [skills]))

        self.assertTrue(output["result"]["reason"].endswith(": README.md"), output["result"]["reason"])
        docs = [skills, {"file": "/repo/README.md", "none": "internal"}]
        self.assertEqual(sync_proofs(run("commit-s", sync=sync, replies=docs_reply("commit-s", docs))),
                         ["README.md: none: internal", "skills/README.md: +2 lines"])

    def test_exact_entry_wins_over_a_file_of_the_same_name(self):
        docs = [{"file": "lib/README.md", "change": "+2 lines"}, {"file": "README.md", "none": "internal"}]

        self.assertEqual(sync_proofs(run("commit-s", sync=["README.md"], replies=docs_reply("commit-s", docs))),
                         ["README.md: none: internal"])

    def test_sync_target_on_2_lines_needs_1_entry(self):
        output = run("commit-s", sync=["CHANGELOG.md", "CHANGELOG.md <- new files"])

        self.assertEqual(sync_proofs(output), ["CHANGELOG.md: +1 line"])

    # The guard trims the lines of the list, so the workflow has to end up with the same targets.
    def test_sync_lines_are_split_like_in_the_guard(self):
        output = run("commit-s", sync=["  CHANGELOG.md\t<-  lib/  ", "CHANGELOG.md  "])

        self.assertEqual(output["result"]["status"], "done", output["result"].get("reason"))
        self.assertEqual(sync_proofs(output), ["CHANGELOG.md: +1 line"])

    def test_windows_path_answers_its_sync_target(self):
        docs = [{"file": "C:\\repo\\docs\\guide.md", "none": "internal"}]

        self.assertEqual(sync_proofs(run("commit-s", sync=["docs/guide.md"], replies=docs_reply("commit-s", docs))),
                         ["docs/guide.md: none: internal"])

    def test_entry_without_the_leading_slash_answers_a_root_target(self):
        for file in ("/README.md", "README.md", "/repo/README.md"):
            with self.subTest(file=file):
                output = run("commit-s", sync=["/README.md"],
                             replies=docs_reply("commit-s", [{"file": file, "none": "internal"}]))

                self.assertEqual(sync_proofs(output), ["/README.md: none: internal"])

    def test_file_name_that_only_ends_like_a_sync_target_doesnt_answer_it(self):
        for file in ("OLD-CHANGELOG.md", "CHANGELOG.md.bak", "changelog.md"):
            with self.subTest(file=file):
                output = run("commit-s", sync=["CHANGELOG.md"], replies=docs_reply("commit-s", [{"file": file, "change": "+1"}]))

                self.assertEqual(output["result"]["status"], "stopped")

    # The commit guard denies a `none` without a reason too, so the run stops before it writes such a record.
    def test_sync_entry_with_an_empty_answer_stops(self):
        for answer in ({"change": ""}, {"none": ""}, {"change": " ", "none": " "}):
            with self.subTest(answer=answer):
                output = run("commit-m", sync=["CHANGELOG.md"],
                             replies=docs_reply("commit-m", [dict(answer, file="CHANGELOG.md")]))

                self.assertEqual(output["result"]["status"], "stopped")
                self.assertTrue(output["result"]["reason"].endswith(": CHANGELOG.md"), output["result"]["reason"])

    def test_sync_entry_with_an_empty_change_gives_its_reason(self):
        docs = [{"file": "CHANGELOG.md", "change": "", "none": "internal"}]

        self.assertEqual(sync_proofs(run("commit-m", sync=["CHANGELOG.md"], replies=docs_reply("commit-m", docs))),
                         ["CHANGELOG.md: none: internal"])

    # The commit guard ignores the list at docs off.
    def test_docs_off_ignores_the_sync_items(self):
        for workflow in COMMIT_WORKFLOWS:
            with self.subTest(workflow=workflow):
                replies = docs_reply(workflow, [])
                self.assertEqual(run(workflow, docs="off", sync=SYNC, replies=replies),
                                 run(workflow, docs="off", replies=replies))

    def test_empty_sync_list_changes_nothing(self):
        for workflow in COMMIT_WORKFLOWS + PR_WORKFLOWS:
            with self.subTest(workflow=workflow):
                plain = full_run(workflow)
                replies = pr_replies() if workflow in PR_WORKFLOWS else REPLIES
                self.assertEqual(run(workflow, sync=[], commits=SERIES, replies=replies), plain)
                self.assertEqual(sync_proofs(plain), [])
                for item in plain["calls"]:
                    self.assertNotIn("Sync items", item["prompt"])
                    self.assertNotIn("Sync answers", item["prompt"])

    # Every writing agent of a pr workflow commits by itself, so it writes the records the guard reads. A record
    # that the driver writes after the run would count for its next commit.
    def test_pr_agents_record_their_sync_answers_themselves(self):
        for workflow in PR_WORKFLOWS:
            with self.subTest(workflow=workflow):
                output = run_pr(workflow, sync=SYNC, replies=pr_sync_replies())

                for number in (1, 2, 3):
                    self.assertIn("- plugin.json <- new files\n", call(output, f"build:{number}")["prompt"])
                for item in output["calls"]:
                    writes = item["label"].split(":")[0] in ("build", "harden", "fix")
                    self.assertEqual('ledger.js add sync "<target>: <answer>"' in item["prompt"], writes,
                                     item["label"])
                self.assertEqual(sync_proofs(output), [])

    def test_pr_build_without_an_entry_for_a_sync_item_stops(self):
        output = run_pr(sync=["CHANGELOG.md", "README.md"])

        self.assertEqual(output["result"]["stage"], "build")
        self.assertTrue(output["result"]["reason"].startswith("build:1: "), output["result"]["reason"])
        self.assertIn("README.md", output["result"]["reason"])
        self.assertNotIn("build:2", labels(output))

    def test_pr_docs_pass_gets_the_sync_items_and_stops_without_an_entry(self):
        for workflow in PR_WORKFLOWS:
            with self.subTest(workflow=workflow):
                output = run_pr(workflow, sync=SYNC, replies=pr_sync_replies(SYNC_DOCS[:1]))

                self.assertIn("\n- CHANGELOG.md\n- docs of other types\n- plugin.json <- new files\n",
                              call(output, "harden:polish")["prompt"])
                self.assertEqual(output["result"]["stage"], "harden")
                self.assertTrue(output["result"]["reason"].endswith(": docs of other types, plugin.json"),
                                output["result"]["reason"])
                self.assertEqual(labels(output)[-1], "harden:polish")

    def test_pr_reviewers_get_the_sync_answers_of_each_commit_and_the_docs_pass(self):
        answers = [{"file": target, "none": "already in sync"} for target in ("CHANGELOG.md", "docs of other types",
                                                                              "plugin.json")]
        lines = "".join(f"\n- {answer}" for answer in SYNC_PROOFS)
        polish = "".join(f"\n- {answer['file']}: none: already in sync" for answer in answers)
        builds = "".join(f"\nCommit {number}/3 {commit}:{lines}" for number, commit in enumerate(HASHES, 1))
        for workflow in PR_WORKFLOWS:
            output = run_pr(workflow, sync=SYNC, replies=pr_sync_replies(answers))
            for item in output["calls"]:
                with self.subTest(workflow=workflow, label=item["label"]):
                    self.assertEqual(f"\n\nSync answers:{builds}\nDocs pass:{polish}" in item["prompt"],
                                     item["label"].startswith("review:"))


@unittest.skipIf(shutil.which("node") is None, NO_NODE)
class Stops(unittest.TestCase):
    def test_build_without_a_failing_test_stops_before_the_attack(self):
        replies = replies_with(build=dict(REPLIES["build"], assertion=" "))
        output = run("commit-l", replies=replies)

        self.assertEqual(output["result"]["status"], "stopped")
        self.assertEqual(output["result"]["stage"], "build")
        self.assertEqual(labels(output), ["plan", "build"])
        self.assertEqual(stages(output), ["plan"])

    def test_build_that_isnt_green_stops_with_the_last_lines(self):
        replies = replies_with(build=dict(REPLIES["build"], green=False, staged=[],
                                          commands=[{"command": "python3 -m unittest", "lastLine": "FAILED (failures=1)"}]))
        output = run("commit-l", replies=replies)

        self.assertEqual(output["result"]["stage"], "build")
        self.assertIn("FAILED (failures=1)", output["result"]["reason"])
        self.assertNotIn("harden:attack", labels(output))

    # The reply judges every finding, so only the failing CI commands can stop it.
    def test_fix_that_isnt_green_stops(self):
        replies = replies_with(fix=dict(REPLIES["fix"], green=False))
        output = run("commit-l", replies=replies)

        self.assertEqual(output["result"]["status"], "stopped")
        self.assertEqual(output["result"]["stage"], "fix")
        self.assertIn("CI commands fail", output["result"]["reason"])

    # Every finding above nit comes back as fixed or rebutted, so none of them gets lost or put off.
    def test_fix_that_leaves_out_a_finding_stops(self):
        replies = replies_with(fix={"fixed": [{"finding": "crashes on a BOM", "change": "strip the BOM"}],
                                    "rebutted": [], "green": True})
        output = run("commit-l", replies=replies)

        self.assertEqual(output["result"]["stage"], "fix")
        self.assertIn("1 of 2 findings", output["result"]["reason"])
        self.assertNotIn("fix", stages(output))

    def test_agent_that_doesnt_return_stops(self):
        for label in ("harden:attack", "harden:polish"):
            with self.subTest(label=label):
                output = run("commit-l", replies=replies_with(**{label: None}))
                self.assertEqual(output["result"]["stage"], "harden")
                self.assertNotIn("review:correctness", labels(output))
        for label in ["plan", "build", "fix"]:
            with self.subTest(label=label):
                output = run("commit-l", replies=replies_with(**{label: None}))
                self.assertEqual(output["result"]["stage"], label)
                self.assertIn("didn't return", output["result"]["reason"])

    def test_attack_that_isnt_green_stops_before_the_polish(self):
        output = run("commit-l", replies=attacked(green=False))

        self.assertEqual(output["result"]["stage"], "harden")
        self.assertIn("attack", output["result"]["reason"])
        self.assertNotIn("harden:polish", labels(output))
        self.assertNotIn("harden", stages(output))

    def test_harden_that_isnt_green_stops_before_the_review(self):
        output = run("commit-l", replies=polished(green=False))

        self.assertEqual(output["result"]["stage"], "harden")
        self.assertNotIn("review:correctness", labels(output))
        self.assertNotIn("harden", stages(output))

    def test_simplify_pass_without_a_simplify_part_stops(self):
        for output in (run("commit-l", replies=polish_without("simplify")),
                       run_pr("pr-l", replies=dict(pr_replies(), **{"harden:polish": polish_without("simplify")["harden:polish"]}))):
            with self.subTest(workflow=output["meta"]["name"]):
                self.assertEqual(output["result"]["stage"], "harden")
                self.assertIn("simplify", output["result"]["reason"])
                self.assertNotIn("review:correctness", labels(output))

    # An empty list would give an empty proof, which ledger.js doesn't take.
    def test_docs_pass_without_an_entry_stops(self):
        output = run("commit-l", replies=polished(docs=[]))

        self.assertEqual(output["result"]["stage"], "harden")
        self.assertIn("docs", output["result"]["reason"])

    def test_review_lens_that_doesnt_return_stops_before_fix(self):
        output = run("commit-l", replies=replies_with(**{"review:design": None}))

        self.assertEqual(output["result"]["stage"], "review")
        self.assertNotIn("fix", labels(output))

    # Every workflow has a review. Review agents always get their model by name. Without it the run stops before any
    # agent starts.
    def test_missing_review_model_stops_before_any_agent(self):
        for workflow in COMMIT_WORKFLOWS + PR_WORKFLOWS:
            with self.subTest(workflow=workflow):
                output = run(workflow, commits=SERIES, models={"work": {"model": "work-model"}})
                self.assertEqual(output["result"]["status"], "stopped")
                self.assertIn("review model", output["result"]["reason"])
                self.assertEqual(output["calls"], [])

    # Without a work model the work stages run on the session's model.
    def test_missing_work_model_runs_the_work_on_the_session_model(self):
        output = run("commit-l", models={"review": {"model": "review-model"}})

        self.assertEqual(output["result"]["status"], "done")
        self.assertNotIn("model", call(output, "build"))

    def test_missing_ci_commands_stop_before_any_agent(self):
        output = run("commit-l", ci=[])

        self.assertEqual(output["result"]["status"], "stopped")
        self.assertEqual(output["calls"], [])


@unittest.skipIf(shutil.which("node") is None, NO_NODE)
class Agents(unittest.TestCase):
    def test_plan_and_review_run_on_the_review_model_at_low_effort(self):
        output = run("commit-l")

        for label in ["plan", "review:correctness", "review:design", "review:tests", "review:prose"]:
            with self.subTest(label=label):
                self.assertEqual(call(output, label)["model"], "review-model")
                self.assertEqual(call(output, label)["effort"], "low")

    def test_work_stages_run_on_the_work_model(self):
        output = run("commit-l")

        for label in ["build", "harden:attack", "harden:polish", "fix"]:
            with self.subTest(label=label):
                self.assertEqual(call(output, label)["model"], "work-model")
                self.assertNotIn("effort", call(output, label))

    def test_effort_given_by_the_driver_wins(self):
        output = run("commit-l", models={"review": {"model": "review-model", "effort": "high"},
                                         "work": {"model": "work-model", "effort": "medium"}})

        self.assertEqual(call(output, "plan")["effort"], "high")
        self.assertEqual(call(output, "build")["effort"], "medium")

    def test_fix_returns_rebutted_not_skipped(self):
        schema = call(run("commit-l"), "fix")["schema"]

        self.assertIn("rebutted", schema["required"])
        self.assertNotIn("skipped", schema["properties"])

    def test_each_stage_runs_as_its_plugin_agent(self):
        for item in run("commit-l")["calls"] + run_pr("pr-m")["calls"]:
            stage = item["label"].split(":")[0]
            with self.subTest(label=item["label"]):
                self.assertEqual(item["agentType"], f"{PLUGIN['name']}:stage-{stage}")

    def test_every_prompt_has_the_inputs_of_every_stage(self):
        for workflow, size in (("commit-s", "S"), ("commit-m", "M"), ("commit-l", "L")):
            for item in run(workflow)["calls"]:
                with self.subTest(workflow=workflow, label=item["label"]):
                    for text in [ARGS["subject"], ARGS["spec"], ARGS["houseBrief"], ARGS["briefs"], "ruff check .",
                                 f"size {size}", "main"]:
                        self.assertIn(text, item["prompt"])

    # A pr workflow puts the size of its stages and every commit of the series in each prompt.
    def test_every_pr_prompt_has_the_scope_and_the_series(self):
        for workflow, size in (("pr-m", "M"), ("pr-l", "L")):
            for item in run_pr(workflow)["calls"]:
                with self.subTest(workflow=workflow, label=item["label"]):
                    self.assertIn(f"Scope: pr, stages of size {size}. Commits:\n1. Add the config parser", item["prompt"])

    # A stage agent that chats between its tool calls costs the driver's context, so every prompt opens with the
    # reminder to keep to the work.
    def test_every_prompt_starts_with_the_focus_reminder(self):
        for output in (run("commit-l"), run("commit-s"), run_pr("pr-m")):
            for item in output["calls"]:
                with self.subTest(label=item["label"]):
                    self.assertTrue(item["prompt"].startswith(FOCUS + "\n"), item["prompt"][:120])

    # Replies go back to the driver, so they come in fragments. Repo text keeps full sentences.
    def test_every_prompt_asks_for_a_terse_reply(self):
        for item in run("commit-l")["calls"]:
            with self.subTest(label=item["label"]):
                self.assertIn("Reply: terse full", item["prompt"])

    # Every writing stage runs each CI command whole by default. Only the driver can narrow the runs.
    def test_affected_tests_are_opt_in(self):
        for item in run("commit-l")["calls"]:
            with self.subTest(label=item["label"], tests="default"):
                self.assertNotIn("Tests:", item["prompt"])
        for item in run("commit-l", tests="affected")["calls"]:
            with self.subTest(label=item["label"], tests="affected"):
                writes = item["label"].split(":")[0] in ("build", "harden", "fix")
                self.assertEqual("Tests: affected" in item["prompt"], writes)
        for item in run("commit-l", tests="all")["calls"]:
            with self.subTest(label=item["label"], tests="all"):
                self.assertNotIn("Tests:", item["prompt"])

    # A writing stage repairs red itself and runs its chain again. Only one that can't get green stops the run, and
    # the driver needs its reason to show the user.
    def test_stage_that_cant_get_green_stops_with_its_reason(self):
        why = {"green": False, "reason": "port 80 is taken"}
        cases = [
            ("build", replies_with(build=dict(REPLIES["build"], **why))),
            ("harden:attack", attacked(**why)),
            ("harden:polish", polished(**why)),
            ("fix", replies_with(fix=dict(REPLIES["fix"], **why))),
        ]
        for label, replies in cases:
            with self.subTest(label=label):
                output = run("commit-l", replies=replies)
                self.assertEqual(output["result"]["status"], "stopped")
                self.assertEqual(output["result"]["stage"], label.split(":")[0])
                self.assertIn("port 80 is taken", output["result"]["reason"])

    def test_writing_schemas_take_a_reason(self):
        output = run("commit-l")

        for label in ("build", "harden:attack", "harden:polish", "fix"):
            with self.subTest(label=label):
                schema = call(output, label)["schema"]
                self.assertIn("reason", schema["properties"])
                self.assertNotIn("reason", schema["required"])
        for label in ("plan", "review:correctness"):
            with self.subTest(label=label):
                self.assertNotIn("reason", call(output, label)["schema"]["properties"])

    # The runtime checks each reply against its schema, so a schema that goes away lets a broken reply through.
    def test_every_agent_gets_a_schema_for_its_reply(self):
        output = run("commit-l")

        for item in output["calls"]:
            with self.subTest(label=item["label"]):
                self.assertEqual(item["schema"]["type"], "object")
                self.assertTrue(item["schema"]["required"])

    # An empty list would give an empty proof, which ledger.js doesn't take.
    def test_lists_behind_a_proof_need_at_least_1_item(self):
        output = run("commit-l")

        self.assertEqual(call(output, "plan")["schema"]["properties"]["research"]["minItems"], 1)
        self.assertEqual(call(output, "build")["schema"]["properties"]["commands"]["minItems"], 1)

    def test_docs_entry_needs_a_change_or_a_reason(self):
        entry = call(run("commit-l"), "harden:polish")["schema"]["properties"]["docs"]["items"]

        self.assertEqual(entry["anyOf"], [{"required": ["change"]}, {"required": ["none"]}])

    def test_later_stages_get_the_plan_of_the_plan_stage(self):
        for item in run("commit-l")["calls"][1:]:
            with self.subTest(label=item["label"]):
                self.assertIn("test_empty_file", item["prompt"])

    def test_review_lenses_name_their_lens(self):
        output = run("commit-l")

        for lens in ["correctness", "design", "tests", "prose"]:
            self.assertIn(f"Lens: {lens}", call(output, f"review:{lens}")["prompt"])
        self.assertIn("Lens: all", call(run("commit-m"), "review:all")["prompt"])

    def test_agents_run_in_their_phases(self):
        output = run("commit-l")

        self.assertEqual(call(output, "plan")["phase"], "Plan")
        self.assertEqual(call(output, "build")["phase"], "Build")
        self.assertEqual(call(output, "harden:attack")["phase"], "Harden")
        self.assertEqual(call(output, "harden:polish")["phase"], "Harden")
        self.assertEqual(call(output, "review:design")["phase"], "Review")
        self.assertEqual(call(output, "fix")["phase"], "Fix")


@unittest.skipIf(shutil.which("node") is None, NO_NODE)
class Resume(unittest.TestCase):
    # A relaunch with the same arguments sends the same prompts, so the runtime returns the saved results.
    def test_same_arguments_send_the_same_prompts(self):
        self.assertEqual(run("commit-l")["calls"], run("commit-l")["calls"])

    # The note goes only to the stage that stopped, so the stages before it keep their saved results.
    def test_resume_note_goes_only_to_its_stage(self):
        plain = run("commit-l")["calls"]
        resumed = run("commit-l", resumeNotes={"fix": "the BOM is already stripped"})["calls"]

        for before, after in zip(plain, resumed):
            if after["label"] == "fix":
                self.assertNotEqual(before["prompt"], after["prompt"])
                self.assertIn("the BOM is already stripped", after["prompt"])
            else:
                self.assertEqual(before["prompt"], after["prompt"])

    # A 2nd stop keeps the note of the 1st, so the stages that already ran on the 1st resume keep their saved results.
    def test_resume_notes_of_2_stages_leave_the_other_prompts_alone(self):
        first = run("commit-l", resumeNotes={"harden": "the formatter already ran"})["calls"]
        second = run("commit-l", resumeNotes={"harden": "the formatter already ran",
                                              "fix": "the BOM is already stripped"})["calls"]

        for before, after in zip(first, second):
            if after["label"] == "fix":
                self.assertIn("the BOM is already stripped", after["prompt"])
                self.assertNotEqual(before["prompt"], after["prompt"])
            else:
                self.assertEqual(before["prompt"], after["prompt"])
        self.assertIn("the formatter already ran", call({"calls": second}, "harden:polish")["prompt"])

    # A note keyed by the stage reaches both agents of Harden, a note keyed by the label only the one that stopped.
    def test_resume_note_of_the_polish_leaves_the_attack_alone(self):
        plain = run("commit-l")["calls"]
        resumed = run("commit-l", resumeNotes={"harden:polish": "the formatter already ran"})["calls"]
        both = run("commit-l", resumeNotes={"harden": "the formatter already ran"})

        self.assertEqual(call({"calls": plain}, "harden:attack"), call({"calls": resumed}, "harden:attack"))
        self.assertIn("the formatter already ran", call({"calls": resumed}, "harden:polish")["prompt"])
        for label in ("harden:attack", "harden:polish"):
            with self.subTest(label=label):
                self.assertIn("the formatter already ran", call(both, label)["prompt"])


# Returns the source text of the meta block, from `export const meta = {` to the first line that is only `}`.
def meta_source(workflow):
    with open(script(workflow), encoding="utf-8") as file:
        match = re.search(r"^export const meta = (\{.*?^\})", file.read(), re.S | re.M)
    assert match is not None, f"no meta block in {workflow}.js"
    return match.group(1)


def full_run(workflow):
    return run_pr(workflow) if workflow in PR_WORKFLOWS else run(workflow)


@unittest.skipIf(shutil.which("node") is None, NO_NODE)
class Generated(unittest.TestCase):
    # A workflow script can't import, so the generator writes the shared body into each script. A change to the body or
    # to a config that didn't go through the generator leaves the scripts apart.
    def test_checked_in_scripts_match_the_generator(self):
        process = generator("--check")

        self.assertEqual(process.returncode, 0, process.stderr)

    def test_check_flags_a_missing_script(self):
        with tempfile.TemporaryDirectory() as folder:
            generator(folder)
            os.remove(os.path.join(folder, "commit-m.js"))

            process = generator("--check", folder)

        self.assertEqual(process.returncode, 1)
        self.assertIn("commit-m.js is missing\n", process.stderr)

    def test_check_flags_a_script_that_differs(self):
        with tempfile.TemporaryDirectory() as folder:
            generator(folder)
            with open(os.path.join(folder, "pr-l.js"), "a", encoding="utf-8") as file:
                file.write("// changed by hand\n")

            process = generator("--check", folder)

        self.assertEqual(process.returncode, 1)
        self.assertIn("pr-l.js differs from the generated script\n", process.stderr)

    # A file that isn't a script would still ship with the plugin, so every entry the generator doesn't write counts.
    def test_check_flags_every_entry_it_doesnt_write(self):
        for name in ("old.js", "notes.txt", "drafts"):
            with self.subTest(entry=name), tempfile.TemporaryDirectory() as folder:
                generator(folder)
                path = os.path.join(folder, name)
                if "." in name:
                    open(path, "w", encoding="utf-8").close()
                else:
                    os.mkdir(path)

                process = generator("--check", folder)

                self.assertEqual(process.returncode, 1)
                self.assertIn(f"{name} isn't a generated workflow\n", process.stderr)

    def test_generator_lists_every_workflow(self):
        listed = [workflow["file"] for workflow in json.loads(generator("--json").stdout)]

        self.assertEqual(sorted(listed), sorted(f"{name}.js" for name in COMMIT_WORKFLOWS + PR_WORKFLOWS))

    # The runtime finds meta at the top of the file.
    def test_every_script_starts_with_its_meta(self):
        for workflow in COMMIT_WORKFLOWS + PR_WORKFLOWS:
            with self.subTest(workflow=workflow), open(script(workflow), encoding="utf-8") as file:
                self.assertTrue(file.read().startswith("export const meta = {"))

    # The card of a run shows the phases of meta, so a full run calls phase() with exactly those titles, in order.
    def test_meta_phases_are_the_phases_the_script_calls(self):
        expected = {"commit-s": ["Build", "Review", "Fix"], "commit-m": ["Build", "Harden", "Review", "Fix"],
                    "commit-l": ["Plan", "Build", "Harden", "Review", "Fix"],
                    "pr-m": ["Plan", "Build", "Harden", "Review", "Fix"],
                    "pr-l": ["Plan", "Build", "Harden", "Review", "Fix"]}
        for workflow, phases in expected.items():
            with self.subTest(workflow=workflow):
                output = full_run(workflow)
                self.assertEqual([phase["title"] for phase in output["meta"]["phases"]], phases)
                self.assertEqual(output["phases"], phases)

    # The runtime reads meta without running the script. Only a literal works there: no variables, calls, spreads or
    # template strings.
    def test_meta_is_a_pure_literal(self):
        for workflow in COMMIT_WORKFLOWS + PR_WORKFLOWS:
            with self.subTest(workflow=workflow):
                without_strings = re.sub(r"'(?:\\.|[^'\\\n])*'", "''", meta_source(workflow))
                self.assertNotIn("`", without_strings)
                self.assertNotIn("...", without_strings)
                self.assertRegex(re.sub(r"\b\w+:", "", without_strings), r"^[\s{}\[\],']*$")

    # Each workflow shows its own name and description in the workflow list.
    def test_meta_is_named_after_its_file_and_described(self):
        descriptions = set()
        for workflow in COMMIT_WORKFLOWS + PR_WORKFLOWS:
            meta = full_run(workflow)["meta"]
            with self.subTest(workflow=workflow):
                self.assertEqual(meta["name"], workflow)
                self.assertNotIn(meta["description"], descriptions)
                descriptions.add(meta["description"])


class Install(unittest.TestCase):
    def test_node_is_installed_in_ci(self):
        if not os.environ.get("CI"):
            self.skipTest("only checked in CI")
        self.assertIsNotNone(shutil.which("node"), NO_NODE)


class Plugin(unittest.TestCase):
    # Claude Code doesn't find the scripts by itself because they aren't in the workflows folder of the repo root.
    def test_plugin_ships_the_workflows(self):
        self.assertEqual(os.path.normpath(os.path.join(ROOT, PLUGIN["workflows"])), os.path.normpath(FOLDER))
        self.assertFalse(os.path.exists(os.path.join(ROOT, "workflows")))


if __name__ == "__main__":
    unittest.main()
