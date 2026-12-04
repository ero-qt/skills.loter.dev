"""Tests for skills/work-loop/workflows/commit-cycle.js, run with `python3 -m unittest`.

The script runs in tests/workflow_harness.js, which stands in for the workflow runtime and returns a set reply for
each agent label.
"""

import json
import os
import shutil
import subprocess
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCRIPT = os.path.join(ROOT, "skills", "work-loop", "workflows", "commit-cycle.js")
HARNESS = os.path.join(ROOT, "tests", "workflow_harness.js")
NODE = shutil.which("node") or "node"
FOCUS = "Focus exclusively on work. Send no or very few messages between swaths of tool calls."

ARGS = {
    "subject": "Add a parser for config files",
    "size": "L",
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


def run(args=None, replies=None, **changes):
    payload = {"script": SCRIPT, "args": dict(args or ARGS, **changes), "replies": REPLIES if replies is None else replies}
    process = subprocess.run([NODE, HARNESS], input=json.dumps(payload), capture_output=True, encoding="utf-8")
    if process.returncode != 0:
        raise AssertionError(process.stderr)
    return json.loads(process.stdout)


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


@unittest.skipIf(shutil.which("node") is None, "node is not installed")
class Stages(unittest.TestCase):
    # An L commit runs every agent stage: Harden before the review, 4 review lenses at the same time, then a fix round
    # for the findings.
    def test_L_runs_every_stage_in_order(self):
        output = run()

        self.assertIsNone(output["error"])
        self.assertEqual(output["result"]["status"], "done")
        self.assertEqual(labels(output), ["plan", "build", "harden:attack", "harden:polish", "review:correctness",
                                          "review:design", "review:tests", "review:prose", "fix"])
        self.assertEqual(stages(output), ["plan", "build", "harden", "docs", "review", "fix"])

    # At scope commit the main session's PR plan has the entry of an M commit, so M runs no Plan agent.
    def test_M_runs_build_harden_1_review_and_fix(self):
        output = run(size="M")

        self.assertEqual(output["result"]["status"], "done")
        self.assertEqual(labels(output), ["build", "harden:attack", "harden:polish", "review:all", "fix"])
        self.assertEqual(stages(output), ["build", "harden", "docs", "review", "fix"])

    def test_M_build_gets_the_spec_and_no_plan(self):
        output = run(size="M")

        self.assertNotIn("Plan:", call(output, "build")["prompt"])
        self.assertIn(ARGS["spec"], call(output, "build")["prompt"])
        self.assertNotIn("Angles from the plan", call(output, "harden:attack")["prompt"])

    # A run of scope pr has 1 spec for the whole series, so M keeps Plan there to plan each commit.
    def test_M_at_scope_pr_keeps_the_plan(self):
        series = [dict(SERIES[1]), dict(SERIES[1], subject="Print the merged settings")]
        plan = dict(PLAN, commits=[dict(commit, files=[], tests=[]) for commit in series])

        self.assertEqual(labels(run_pr(series=series, replies=pr_replies(plan=plan)))[0], "plan")

    # Plan is a stage of M at scope pr, so the driver can drop it there like any stage of the size.
    def test_M_at_scope_pr_can_drop_the_plan(self):
        series = [dict(SERIES[1]), dict(SERIES[1], subject="Print the merged settings")]
        output = run_pr(series=series, skip={"plan": "the issue has the plan"})

        self.assertEqual(output["result"]["status"], "done")
        self.assertEqual(labels(output)[:2], ["build:1", "build:2"])
        self.assertIn("plan: the issue has the plan", skips(output))

    def test_skip_of_plan_at_M_stops(self):
        output = run(size="M", skip={"plan": "the issue has the plan"})

        self.assertEqual(output["result"]["stage"], "start")
        self.assertIn("plan", output["result"]["reason"])
        self.assertEqual(output["calls"], [])

    # The reviewers read what Harden changed, so nothing that changes the code runs after the fix round.
    def test_harden_runs_before_the_review_and_nothing_runs_after_fix(self):
        for size in ("M", "L"):
            with self.subTest(size=size):
                order = labels(run(size=size))
                self.assertLess(order.index("build"), order.index("harden:attack"))
                self.assertEqual(order.index("harden:attack") + 1, order.index("harden:polish"))
                self.assertTrue(order[order.index("harden:polish") + 1].startswith("review:"))
                self.assertEqual(order[-1], "fix")

    # The review lenses don't depend on each other, so they start at the same time. The 2 agents of Harden run one
    # after the other, because the polish works on what the attack left.
    def test_only_the_review_agents_run_at_the_same_time(self):
        for size in ("S", "M", "L"):
            with self.subTest(size=size):
                for item in run(size=size)["calls"]:
                    self.assertEqual(item["parallel"], item["label"].startswith("review:"), item["label"])

    # The attack runs in its own agent, which didn't write the code. The cuts and the style work on code that passed
    # its tests, and the docs come last, so they match the code the reviewers see.
    def test_harden_prompts_list_the_passes_of_the_size(self):
        for size in ("M", "L"):
            with self.subTest(size=size):
                self.assertRegex(call(run(size=size), "harden:attack")["prompt"], r"\n\nPasses: attack(\n|$)")
        self.assertIn("Passes: simplify, style, docs\n", call(run(), "harden:polish")["prompt"])
        self.assertIn("Passes: style, docs\n", call(run(size="M"), "harden:polish")["prompt"])
        self.assertIn("Passes: simplify, style\n", call(run(docs="off", replies=polished(docs=[])), "harden:polish")["prompt"])

    # The plan sees where the change can break before the code exists, so its angles go to the attack.
    def test_attack_prompt_has_the_angles_of_the_plan(self):
        output = run()

        self.assertIn("\n\nAngles from the plan:\n- a key that appears in both files", call(output, "harden:attack")["prompt"])
        self.assertNotIn("Angles from the plan", call(output, "harden:polish")["prompt"])

    def test_plan_without_angles_adds_no_angle_line(self):
        attack = call(run(replies=replies_with(plan=dict(PLAN, angles=[]))), "harden:attack")["prompt"]

        self.assertNotIn("Angles from the plan", attack)

    # The UI rows of the angle table are for what a person can do to a UI, so only a change to a UI gets them.
    def test_ui_change_gets_the_ui_angles(self):
        output = run(ui=True)

        self.assertIn("\n\nUI: yes", call(output, "harden:attack")["prompt"])
        self.assertNotIn("UI: yes", call(output, "harden:polish")["prompt"])
        self.assertNotIn("UI: yes", call(run(), "harden:attack")["prompt"])

    # The plan comes before any code, so the docs pass runs even when the plan lists no doc.
    def test_docs_pass_runs_when_the_plan_lists_no_doc(self):
        output = run(replies=replies_with(plan=dict(PLAN, docs=[])))

        self.assertIn("Passes: simplify, style, docs\n", call(output, "harden:polish")["prompt"])
        self.assertIn("docs", stages(output))

    # S has no plan and no Harden, so its 1 reviewer sees the change and the doc change of Build.
    def test_S_runs_build_1_review_and_fix(self):
        output = run(size="S")

        self.assertEqual(output["result"]["status"], "done")
        self.assertEqual(labels(output), ["build", "review:all", "fix"])
        self.assertEqual(stages(output), ["build", "docs", "review", "fix"])

    # Trivial work has no size and no run, so the script stops before it starts an agent.
    def test_trivial_stops_before_any_agent(self):
        output = run(size="trivial")

        self.assertEqual(output["result"]["status"], "stopped")
        self.assertIn("no size", output["result"]["reason"])
        self.assertNotIn("by hand", output["result"]["reason"])
        self.assertEqual(output["calls"], [])

    def test_S_build_gets_no_plan_and_makes_the_docs(self):
        output = run(size="S")
        prompt = call(output, "build")["prompt"]

        self.assertNotIn("Plan:", prompt)
        self.assertIn("no Harden stage", prompt)
        self.assertEqual(proof(output, "docs"), "CHANGELOG.md +1 line")

    def test_S_build_without_a_docs_entry_stops(self):
        output = run(size="S", replies=replies_with(build=dict(REPLIES["build"], docs=[])))

        self.assertEqual(output["result"]["stage"], "build")
        self.assertIn("docs", output["result"]["reason"])
        self.assertNotIn("review:all", labels(output))

    def test_S_at_docs_off_writes_no_docs_record(self):
        output = run(size="S", docs="off")

        self.assertNotIn("no Harden stage", call(output, "build")["prompt"])
        self.assertNotIn("docs", stages(output))

    # Build only makes the docs when no Harden stage runs after it.
    def test_build_of_M_and_L_leaves_the_docs_to_harden(self):
        for size in ("M", "L"):
            with self.subTest(size=size):
                output = run(size=size)
                self.assertNotIn("no Harden stage", call(output, "build")["prompt"])
                self.assertEqual(proof(output, "docs"), "CHANGELOG.md +1, README.md none: internal")

    # A stage dropped by choice starts no agent and gets a skip record with the driver's reason.
    def test_stage_dropped_by_choice_gets_a_skip_record_and_no_agent(self):
        output = run(size="S", skip={"review": "the user asked"})

        self.assertEqual(output["result"]["status"], "done")
        self.assertEqual(labels(output), ["build"])
        self.assertEqual(skips(output), ["review: the user asked", "fix: no review"])

    def test_dropped_harden_and_plan_start_no_agent(self):
        output = run(size="L", skip={"plan": "the issue has the plan", "harden": "the user asked"})

        self.assertEqual(labels(output), ["build", "review:correctness", "review:design", "review:tests", "review:prose", "fix"])
        self.assertEqual(skips(output), ["plan: the issue has the plan", "harden: the user asked"])
        self.assertIn("no Harden stage", call(output, "build")["prompt"])

    def test_dropped_fix_gets_a_skip_record_and_no_agent(self):
        output = run(size="M", skip={"fix": "the user fixes it"})

        self.assertEqual(output["result"]["status"], "done")
        self.assertNotIn("fix", labels(output))
        self.assertEqual(skips(output), ["fix: the user fixes it"])

    # Without Build nothing would be left to review.
    def test_build_cant_be_dropped(self):
        output = run(size="S", skip={"build": "already done"})

        self.assertEqual(output["result"]["status"], "stopped")
        self.assertEqual(output["result"]["stage"], "start")
        self.assertEqual(output["calls"], [])

    def test_skip_of_a_stage_outside_the_size_stops(self):
        output = run(size="S", skip={"harden": "the user asked"})

        self.assertEqual(output["result"]["stage"], "start")
        self.assertIn("harden", output["result"]["reason"])
        self.assertEqual(output["calls"], [])

    # A replaced stage name would drop nothing, so the run stops instead of leaving the stage in without a word.
    def test_skip_of_a_replaced_stage_stops(self):
        for stage in ("red", "implement", "adversarial", "docs", "simplify", "style"):
            with self.subTest(stage=stage):
                output = run(skip={stage: "the user asked"})
                self.assertEqual(output["result"]["stage"], "start")
                self.assertIn(stage, output["result"]["reason"])
                self.assertEqual(output["calls"], [])

    # A stage with nothing to do starts no agent and only gets a skip record with the reason.
    def test_fix_is_skipped_without_findings_above_nit(self):
        replies = replies_with(**{
            "review:correctness": {"verdict": "clean", "findings": []},
            "review:prose": {"verdict": "clean", "findings": []},
            "review:all": {"verdict": "clean", "findings": [
                {"severity": "nit", "location": "config.py:1", "finding": "import order", "trigger": "line 1"}]},
        })
        for size in ("S", "M", "L"):
            with self.subTest(size=size):
                output = run(size=size, replies=replies)
                self.assertNotIn("fix", labels(output))
                self.assertNotIn("fix", stages(output))
                self.assertEqual(skips(output), ["fix: no findings"])

    # Docs is a pass of Harden and not a stage, so docs off leaves the pass out and writes no skip record.
    def test_docs_off_leaves_the_docs_pass_out(self):
        for size in ("M", "L"):
            with self.subTest(size=size):
                output = run(size=size, docs="off", replies=polished(docs=[]))
                self.assertNotIn("docs", stages(output))
                self.assertEqual(skips(output), [])
                self.assertIn("Docs: off", call(output, "harden:polish")["prompt"])

    def test_polish_prompt_has_the_docs_knob(self):
        self.assertIn("Docs: on", call(run(docs="on"), "harden:polish")["prompt"])

    def test_unknown_docs_value_stops_before_any_agent(self):
        output = run(docs="always")

        self.assertEqual(output["result"]["status"], "stopped")
        self.assertIn("always", output["result"]["reason"])
        self.assertEqual(output["calls"], [])

    def test_plan_lists_the_docs_the_change_affects(self):
        schema = call(run(), "plan")["schema"]

        self.assertIn("docs", schema["required"])

    def test_plan_lists_the_angles_for_the_attack(self):
        self.assertIn("angles", call(run(), "plan")["schema"]["required"])

    # The driver shows the nits in the gate, where the user decides on them.
    def test_nits_come_back_for_the_gate(self):
        output = run()

        self.assertEqual([nit["finding"] for nit in output["result"]["nits"]], ["import order"])

    # The fix agent gets the findings it has to judge and not the nits.
    def test_fix_gets_the_findings_above_nit(self):
        prompt = call(run(), "fix")["prompt"]

        self.assertIn("crashes on a BOM", prompt)
        self.assertIn("comment says 'knows'", prompt)
        self.assertNotIn("import order", prompt)


SERIES = [
    {"subject": "Add the config parser", "size": "S"},
    {"subject": "Merge the user and repo settings", "size": "M"},
    {"subject": "Print the merged settings", "size": "S"},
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


def run_pr(series=SERIES, replies=None, **changes):
    return run(replies=pr_replies() if replies is None else replies, scope="pr", commits=series, **changes)


@unittest.skipIf(shutil.which("node") is None, "node is not installed")
class PrScope(unittest.TestCase):
    def test_commit_scope_is_the_default(self):
        self.assertEqual(run()["calls"], run(scope="commit")["calls"])

    # Each commit can only be built on the one before it, so Build runs once per commit in order. The rest runs
    # once on the whole branch.
    def test_pr_scope_builds_every_commit_in_order(self):
        output = run_pr()

        self.assertEqual(output["result"]["status"], "done")
        self.assertEqual(labels(output), ["plan", "build:1", "build:2", "build:3", "harden:attack", "harden:polish",
                                          "review:all", "fix"])

    def test_pr_scope_runs_the_stages_of_the_largest_size(self):
        small = run_pr(series=[SERIES[0], SERIES[2]], replies=pr_replies(plan=None))
        large = run_pr(series=[SERIES[0], dict(SERIES[1], size="L")], replies=pr_replies(**{
            "plan": dict(PLAN, commits=[{"subject": "a", "size": "S", "files": [], "tests": []},
                                        {"subject": "b", "size": "L", "files": [], "tests": []}])}))

        self.assertEqual(labels(small), ["build:1", "build:2", "review:all", "fix"])
        self.assertEqual([label for label in labels(large) if label.startswith("review:")],
                         ["review:correctness", "review:design", "review:tests", "review:prose"])
        self.assertIn("simplify", call(large, "harden:polish")["prompt"])

    # The size argument belongs to scope commit, so a pr run reads the sizes of its commits only.
    def test_pr_scope_ignores_the_size_argument(self):
        self.assertEqual(run_pr(size="L")["calls"], run_pr(size="S")["calls"])

    def test_pr_scope_needs_its_commits(self):
        for commits in (None, []):
            with self.subTest(commits=commits):
                output = run(scope="pr", commits=commits)
                self.assertEqual(output["result"]["stage"], "start")
                self.assertIn("commits", output["result"]["reason"])
                self.assertEqual(output["calls"], [])

    def test_unknown_scope_stops_before_any_agent(self):
        output = run(scope="branch")

        self.assertEqual(output["result"]["stage"], "start")
        self.assertIn("branch", output["result"]["reason"])
        self.assertEqual(output["calls"], [])

    def test_commit_of_the_series_needs_a_size(self):
        for size in (None, "trivial"):
            with self.subTest(size=size):
                output = run_pr(series=[SERIES[0], dict(SERIES[1], size=size)])
                self.assertEqual(output["result"]["stage"], "start")
                self.assertIn("commit 2", output["result"]["reason"])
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

        self.assertIn("2/3: Merge the user and repo settings (size M)", prompt)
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
        commits = run_pr()["result"]["commits"]

        self.assertEqual(commits, [{"subject": commit["subject"], "hash": sha} for commit, sha in zip(SERIES, HASHES)])

    def test_commit_run_returns_no_commits(self):
        self.assertNotIn("commits", run()["result"])

    # At scope commit the run hands the change back staged, and the driver commits it after the gate.
    def test_commit_scope_build_doesnt_commit(self):
        for size in ("S", "M", "L"):
            with self.subTest(size=size):
                output = run(size=size)
                self.assertNotIn("Commit it", call(output, "build")["prompt"])
                self.assertNotIn("commit", call(output, "build")["schema"]["required"])

    def test_pr_scope_at_docs_off_builds_without_docs(self):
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


@unittest.skipIf(shutil.which("node") is None, "node is not installed")
class Records(unittest.TestCase):
    # The failure line comes word for word, so the record shows the test failed before the code existed.
    def test_build_record_has_the_failure_line_and_the_last_lines(self):
        self.assertEqual(proof(run(), "build"),
                         "fails: test_empty_file: expected {} but was None; passes: OK; All checks passed!")

    def test_records_follow_the_proof_forms(self):
        output = run()

        self.assertEqual(proof(output, "plan"), "2 files, 1 tests, 1 sources")
        self.assertEqual(proof(output, "review"), "3 findings, 2 above nit")
        self.assertEqual(proof(output, "fix"), "1 fixed, 1 rebutted")

    def test_harden_record_joins_its_passes(self):
        self.assertEqual(proof(run(), "harden"), "+4 tests, 1 bugs fixed, 2 attacks survived; -9 lines, 1 cuts; "
                                                 "format 0, lint 0, brief 12/12, sibling 1 files")
        self.assertEqual(proof(run(size="M", replies=polish_without("simplify")), "harden"),
                         "+4 tests, 1 bugs fixed, 2 attacks survived; format 0, lint 0, brief 12/12, sibling 1 files")

    # The attacks the code withstood show how hard the attack tried, also when it found nothing.
    def test_attack_returns_the_attacks_the_code_withstood(self):
        output = run(replies=attacked(testsAdded=0, bugsFixed=[]))

        self.assertIn("survived", call(output, "harden:attack")["schema"]["required"])
        self.assertTrue(proof(output, "harden").startswith("+0 tests, 0 bugs fixed, 2 attacks survived; "))

    def test_simplify_without_cuts_records_what_it_checked(self):
        replies = polished(simplify={"cuts": [], "checked": "helpers and options"})

        self.assertIn("; none, checked helpers and options; ", proof(run(replies=replies), "harden"))

    def test_simplify_that_adds_lines_records_a_plus(self):
        replies = polished(simplify={"cuts": [{"what": "split the parse loop", "linesBefore": 4, "linesAfter": 7}],
                                     "checked": "helpers"})

        self.assertIn("; +3 lines, 1 cuts; ", proof(run(replies=replies), "harden"))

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
                self.assertEqual(proof(run(replies=polished(docs=docs)), "docs"), expected)


@unittest.skipIf(shutil.which("node") is None, "node is not installed")
class Stops(unittest.TestCase):
    def test_build_without_a_failing_test_stops_before_the_attack(self):
        replies = replies_with(build=dict(REPLIES["build"], assertion=" "))
        output = run(replies=replies)

        self.assertEqual(output["result"]["status"], "stopped")
        self.assertEqual(output["result"]["stage"], "build")
        self.assertEqual(labels(output), ["plan", "build"])
        self.assertEqual(stages(output), ["plan"])

    def test_build_that_isnt_green_stops_with_the_last_lines(self):
        replies = replies_with(build=dict(REPLIES["build"], green=False, staged=[],
                                          commands=[{"command": "python3 -m unittest", "lastLine": "FAILED (failures=1)"}]))
        output = run(replies=replies)

        self.assertEqual(output["result"]["stage"], "build")
        self.assertIn("FAILED (failures=1)", output["result"]["reason"])
        self.assertNotIn("harden:attack", labels(output))

    # The reply judges every finding, so only the failing CI commands can stop it.
    def test_fix_that_isnt_green_stops(self):
        replies = replies_with(fix=dict(REPLIES["fix"], green=False))
        output = run(replies=replies)

        self.assertEqual(output["result"]["status"], "stopped")
        self.assertEqual(output["result"]["stage"], "fix")
        self.assertIn("CI commands fail", output["result"]["reason"])

    # Every finding above nit comes back as fixed or rebutted, so none of them gets lost or put off.
    def test_fix_that_leaves_out_a_finding_stops(self):
        replies = replies_with(fix={"fixed": [{"finding": "crashes on a BOM", "change": "strip the BOM"}],
                                    "rebutted": [], "green": True})
        output = run(replies=replies)

        self.assertEqual(output["result"]["stage"], "fix")
        self.assertIn("1 of 2 findings", output["result"]["reason"])
        self.assertNotIn("fix", stages(output))

    def test_agent_that_doesnt_return_stops(self):
        for label in ("harden:attack", "harden:polish"):
            with self.subTest(label=label):
                output = run(replies=replies_with(**{label: None}))
                self.assertEqual(output["result"]["stage"], "harden")
                self.assertNotIn("review:correctness", labels(output))
        for label in ["plan", "build", "fix"]:
            with self.subTest(label=label):
                output = run(replies=replies_with(**{label: None}))
                self.assertEqual(output["result"]["stage"], label)
                self.assertIn("didn't return", output["result"]["reason"])

    def test_attack_that_isnt_green_stops_before_the_polish(self):
        output = run(replies=attacked(green=False))

        self.assertEqual(output["result"]["stage"], "harden")
        self.assertIn("attack", output["result"]["reason"])
        self.assertNotIn("harden:polish", labels(output))
        self.assertNotIn("harden", stages(output))

    def test_harden_that_isnt_green_stops_before_the_review(self):
        output = run(replies=polished(green=False))

        self.assertEqual(output["result"]["stage"], "harden")
        self.assertNotIn("review:correctness", labels(output))
        self.assertNotIn("harden", stages(output))

    def test_L_harden_without_a_simplify_part_stops(self):
        output = run(replies=polish_without("simplify"))

        self.assertEqual(output["result"]["stage"], "harden")
        self.assertIn("simplify", output["result"]["reason"])
        self.assertNotIn("review:correctness", labels(output))

    # An empty list would give an empty proof, which ledger.js doesn't take.
    def test_docs_pass_without_an_entry_stops(self):
        output = run(replies=polished(docs=[]))

        self.assertEqual(output["result"]["stage"], "harden")
        self.assertIn("docs", output["result"]["reason"])

    def test_review_lens_that_doesnt_return_stops_before_fix(self):
        output = run(replies=replies_with(**{"review:design": None}))

        self.assertEqual(output["result"]["stage"], "review")
        self.assertNotIn("fix", labels(output))

    # Plan and review agents always get their model by name, so a missing review model stops before any agent starts.
    def test_missing_review_model_stops_before_any_agent(self):
        for size in ("S", "M", "L"):
            with self.subTest(size=size):
                output = run(size=size, models={"work": {"model": "work-model"}})
                self.assertEqual(output["result"]["status"], "stopped")
                self.assertIn("review model", output["result"]["reason"])
                self.assertEqual(output["calls"], [])

    # Only plan and review agents run on the review model, so a run without them doesn't need it.
    def test_run_without_plan_and_review_doesnt_need_the_review_model(self):
        output = run(size="S", skip={"review": "the user asked"}, models={"work": {"model": "work-model"}})

        self.assertEqual(output["result"]["status"], "done")
        self.assertEqual(labels(output), ["build"])

    # Plan runs on the review model too, so dropping only the review still needs it.
    def test_dropped_review_still_needs_the_review_model_for_the_plan(self):
        output = run(size="L", skip={"review": "the user asked"}, models={"work": {"model": "work-model"}})

        self.assertEqual(output["result"]["stage"], "start")
        self.assertIn("review model", output["result"]["reason"])
        self.assertEqual(output["calls"], [])

    # M plans only at scope pr, so an M commit without its review needs no review model.
    def test_M_without_review_needs_no_review_model(self):
        output = run(size="M", skip={"review": "the user asked"}, models={"work": {"model": "work-model"}})

        self.assertEqual(output["result"]["status"], "done")
        self.assertEqual(labels(output), ["build", "harden:attack", "harden:polish"])

    # Without a work model the work stages run on the session's model.
    def test_missing_work_model_runs_the_work_on_the_session_model(self):
        output = run(models={"review": {"model": "review-model"}})

        self.assertEqual(output["result"]["status"], "done")
        self.assertNotIn("model", call(output, "build"))

    def test_unknown_size_stops_before_any_agent(self):
        output = run(size="huge")

        self.assertEqual(output["result"]["status"], "stopped")
        self.assertIn("huge", output["result"]["reason"])
        self.assertEqual(output["calls"], [])

    def test_missing_ci_commands_stop_before_any_agent(self):
        output = run(ci=[])

        self.assertEqual(output["result"]["status"], "stopped")
        self.assertEqual(output["calls"], [])


@unittest.skipIf(shutil.which("node") is None, "node is not installed")
class Agents(unittest.TestCase):
    def test_plan_and_review_run_on_the_review_model_at_low_effort(self):
        output = run()

        for label in ["plan", "review:correctness", "review:design", "review:tests", "review:prose"]:
            with self.subTest(label=label):
                self.assertEqual(call(output, label)["model"], "review-model")
                self.assertEqual(call(output, label)["effort"], "low")

    def test_work_stages_run_on_the_work_model(self):
        output = run()

        for label in ["build", "harden:attack", "harden:polish", "fix"]:
            with self.subTest(label=label):
                self.assertEqual(call(output, label)["model"], "work-model")
                self.assertNotIn("effort", call(output, label))

    def test_effort_given_by_the_driver_wins(self):
        output = run(models={"review": {"model": "review-model", "effort": "high"},
                             "work": {"model": "work-model", "effort": "medium"}})

        self.assertEqual(call(output, "plan")["effort"], "high")
        self.assertEqual(call(output, "build")["effort"], "medium")

    def test_fix_returns_rebutted_not_skipped(self):
        schema = call(run(), "fix")["schema"]

        self.assertIn("rebutted", schema["required"])
        self.assertNotIn("skipped", schema["properties"])

    def test_each_stage_runs_as_its_plugin_agent(self):
        for item in run()["calls"]:
            stage = item["label"].split(":")[0]
            with self.subTest(label=item["label"]):
                self.assertEqual(item["agentType"], f"work-loop:stage-{stage}")

    def test_every_prompt_has_the_inputs_of_every_stage(self):
        for item in run()["calls"]:
            with self.subTest(label=item["label"]):
                for text in [ARGS["subject"], ARGS["spec"], ARGS["houseBrief"], ARGS["briefs"], "ruff check .",
                             "size L", "main"]:
                    self.assertIn(text, item["prompt"])

    # A stage agent that chats between its tool calls costs the driver's context, so every prompt opens with the
    # reminder to keep to the work.
    def test_every_prompt_starts_with_the_focus_reminder(self):
        for output in (run(), run_pr()):
            for item in output["calls"]:
                with self.subTest(label=item["label"]):
                    self.assertTrue(item["prompt"].startswith(FOCUS + "\n"), item["prompt"][:120])

    # Replies go back to the driver, so they come in fragments. Repo text keeps full sentences.
    def test_every_prompt_asks_for_a_terse_reply(self):
        for item in run()["calls"]:
            with self.subTest(label=item["label"]):
                self.assertIn("Reply: terse full", item["prompt"])

    # Every writing stage runs each CI command whole by default. Only the driver can narrow the runs.
    def test_affected_tests_are_opt_in(self):
        for item in run()["calls"]:
            with self.subTest(label=item["label"], tests="default"):
                self.assertNotIn("Tests:", item["prompt"])
        for item in run(tests="affected")["calls"]:
            with self.subTest(label=item["label"], tests="affected"):
                writes = item["label"].split(":")[0] in ("build", "harden", "fix")
                self.assertEqual("Tests: affected" in item["prompt"], writes)
        for item in run(tests="all")["calls"]:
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
                output = run(replies=replies)
                self.assertEqual(output["result"]["status"], "stopped")
                self.assertEqual(output["result"]["stage"], label.split(":")[0])
                self.assertIn("port 80 is taken", output["result"]["reason"])

    def test_writing_schemas_take_a_reason(self):
        output = run()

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
        output = run()

        for item in output["calls"]:
            with self.subTest(label=item["label"]):
                self.assertEqual(item["schema"]["type"], "object")
                self.assertTrue(item["schema"]["required"])

    # An empty list would give an empty proof, which ledger.js doesn't take.
    def test_lists_behind_a_proof_need_at_least_1_item(self):
        output = run()

        self.assertEqual(call(output, "plan")["schema"]["properties"]["research"]["minItems"], 1)
        self.assertEqual(call(output, "build")["schema"]["properties"]["commands"]["minItems"], 1)

    def test_docs_entry_needs_a_change_or_a_reason(self):
        entry = call(run(), "harden:polish")["schema"]["properties"]["docs"]["items"]

        self.assertEqual(entry["anyOf"], [{"required": ["change"]}, {"required": ["none"]}])

    def test_later_stages_get_the_plan_of_the_plan_stage(self):
        for item in run()["calls"][1:]:
            with self.subTest(label=item["label"]):
                self.assertIn("test_empty_file", item["prompt"])

    def test_review_lenses_name_their_lens(self):
        output = run()

        for lens in ["correctness", "design", "tests", "prose"]:
            self.assertIn(f"Lens: {lens}", call(output, f"review:{lens}")["prompt"])
        self.assertIn("Lens: all", call(run(size="M"), "review:all")["prompt"])

    def test_agents_run_in_their_phases(self):
        output = run()

        self.assertEqual(output["phases"], [phase["title"] for phase in output["meta"]["phases"]])
        self.assertEqual(output["phases"], ["Plan", "Build", "Harden", "Review", "Fix"])
        self.assertEqual(call(output, "plan")["phase"], "Plan")
        self.assertEqual(call(output, "build")["phase"], "Build")
        self.assertEqual(call(output, "harden:attack")["phase"], "Harden")
        self.assertEqual(call(output, "harden:polish")["phase"], "Harden")
        self.assertEqual(call(output, "review:design")["phase"], "Review")
        self.assertEqual(call(output, "fix")["phase"], "Fix")


@unittest.skipIf(shutil.which("node") is None, "node is not installed")
class Resume(unittest.TestCase):
    # A relaunch with the same arguments sends the same prompts, so the runtime returns the saved results.
    def test_same_arguments_send_the_same_prompts(self):
        self.assertEqual(run()["calls"], run()["calls"])

    # The note goes only to the stage that stopped, so the stages before it keep their saved results.
    def test_resume_note_goes_only_to_its_stage(self):
        plain = run()["calls"]
        resumed = run(resumeNotes={"fix": "the BOM is already stripped"})["calls"]

        for before, after in zip(plain, resumed):
            if after["label"] == "fix":
                self.assertNotEqual(before["prompt"], after["prompt"])
                self.assertIn("the BOM is already stripped", after["prompt"])
            else:
                self.assertEqual(before["prompt"], after["prompt"])

    # A 2nd stop keeps the note of the 1st, so the stages that already ran on the 1st resume keep their saved results.
    def test_resume_notes_of_2_stages_leave_the_other_prompts_alone(self):
        first = run(resumeNotes={"harden": "the formatter already ran"})["calls"]
        second = run(resumeNotes={"harden": "the formatter already ran",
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
        plain = run()["calls"]
        resumed = run(resumeNotes={"harden:polish": "the formatter already ran"})["calls"]
        both = run(resumeNotes={"harden": "the formatter already ran"})

        self.assertEqual(call({"calls": plain}, "harden:attack"), call({"calls": resumed}, "harden:attack"))
        self.assertIn("the formatter already ran", call({"calls": resumed}, "harden:polish")["prompt"])
        for label in ("harden:attack", "harden:polish"):
            with self.subTest(label=label):
                self.assertIn("the formatter already ran", call(both, label)["prompt"])

    def test_meta_is_named_and_described(self):
        meta = run()["meta"]

        self.assertEqual(meta["name"], "commit-cycle")
        self.assertIn("S, M or L", meta["description"])
        self.assertIn("whole PR", meta["description"])


class Marketplace(unittest.TestCase):
    # The plugin's source is the repo root, so the work-loop entry points at its own workflows folder.
    def test_work_loop_ships_the_workflow(self):
        with open(os.path.join(ROOT, ".claude-plugin", "marketplace.json"), encoding="utf-8") as file:
            plugins = {plugin["name"]: plugin for plugin in json.load(file)["plugins"]}

        folder = os.path.join(ROOT, plugins["work-loop"]["workflows"])
        self.assertEqual(os.path.normpath(os.path.join(folder, "commit-cycle.js")), os.path.normpath(SCRIPT))
        for name, plugin in plugins.items():
            if name != "work-loop":
                with self.subTest(plugin=name):
                    self.assertNotIn("workflows", plugin)
                    self.assertFalse(os.path.exists(os.path.join(ROOT, "workflows")))


if __name__ == "__main__":
    unittest.main()
